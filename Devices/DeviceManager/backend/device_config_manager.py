#!/usr/bin/env python3
"""EPICSAG pilot device configuration manager."""

import argparse
import copy
import glob
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

STORE = Path.home() / ".config/epicsag/devices"

DEFAULTS = {
    "AVL733": {
        "schema_version": 1,
        "device_type": "AVL733",
        "name": "AVL733",
        "connection": {
            "type": "serial", "port": "",
            "baud_rate": 9600, "data_bits": 8,
            "parity": "none", "stop_bits": 1
        },
        "epics": {"pv_prefix": "AVL733"}
    },
    "SGX-BLD1": {
        "schema_version": 1,
        "device_type": "SGX-BLD1",
        "name": "SGX-BLD1",
        "connection": {
            "type": "can", "interface": "can0", "can_id": 598, "bitrate": 500000
        },
        "epics": {"pv_prefix": "SGX:BLD1"}
    }
}

FILES = {"AVL733": "avl733.json", "SGX-BLD1": "sgx_bld1.json"}


def path_for(device):
    if device not in FILES:
        raise ValueError(f"Unsupported device: {device}")
    return STORE / FILES[device]


def discover_serial():
    paths = set()
    for pattern in (
        "/dev/serial/by-id/*", "/dev/ttyUSB*", "/dev/ttyACM*",
        "/dev/ttyS*", "/dev/pts/[0-9]*"
    ):
        paths.update(glob.glob(pattern))

    result = []
    for name in sorted(paths):
        accessible = os.access(name, os.R_OK | os.W_OK)
        result.append({
            "path": name,
            "available": accessible,
            "kind": "virtual" if name.startswith("/dev/pts/")
                    else "serial"
        })
    return result


def discover_can():
    try:
        proc = subprocess.run(
            ["ip", "-j", "-details", "link", "show"],
            capture_output=True, text=True, timeout=5, check=True
        )
        links = json.loads(proc.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return []

    result = []
    for link in links:
        name = link.get("ifname", "")
        if not re.fullmatch(r"can[0-9]+", name):
            continue

        type_path = Path("/sys/class/net") / name / "type"
        try:
            if type_path.read_text().strip() != "280":
                continue
        except OSError:
            continue

        data = link.get("linkinfo", {}).get("info_data", {})
        result.append({
            "name": name,
            "available": True,
            "state": link.get("operstate", "UNKNOWN"),
            "can_state": data.get("state", "unknown"),
            "bitrate": data.get("bittiming", {}).get("bitrate")
        })

    return result


def discover():
    return {
        "serial_ports": discover_serial(),
        "can_interfaces": discover_can()
    }



CAN_HELPER = "/usr/local/sbin/epicsag-can-config"
ALLOWED_CAN_BITRATES = {
    10000, 20000, 50000, 100000, 125000,
    250000, 500000, 800000, 1000000
}


def _run_can_operation(operation, interface, bitrate):
    """Run one restricted operation on the explicitly selected CAN interface."""
    if operation not in {"set-bitrate", "activate"}:
        raise ValueError("Unsupported CAN operation.")

    if not isinstance(interface, str) or not re.fullmatch(
        r"can[0-9]+", interface
    ):
        raise ValueError("Invalid CAN interface name.")

    if isinstance(bitrate, bool) or not isinstance(bitrate, int):
        raise ValueError("CAN bitrate must be an integer.")
    if bitrate not in ALLOWED_CAN_BITRATES:
        raise ValueError("Unsupported CAN bitrate.")

    detected = {item["name"]: item for item in discover_can()}
    if interface not in detected:
        raise ValueError(
            f"{interface} is not a detected SocketCAN interface."
        )

    try:
        proc = subprocess.run(
            [
                "/usr/bin/pkexec", CAN_HELPER,
                operation, interface, str(bitrate)
            ],
            capture_output=True, text=True, timeout=120
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("CAN operation or authentication timed out.")
    except OSError as exc:
        raise RuntimeError(f"Could not run PolicyKit helper: {exc}")

    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip()
        if proc.returncode == 126:
            raise RuntimeError(
                "Administrator authentication was cancelled or denied."
            )
        try:
            detail = json.loads(detail).get("error", detail)
        except (json.JSONDecodeError, AttributeError):
            pass
        raise RuntimeError(detail or "CAN operation failed.")

    try:
        helper_result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise RuntimeError("CAN helper returned an invalid response.")

    if not helper_result.get("success"):
        raise RuntimeError(helper_result.get("error", "CAN operation failed."))

    verified = {item["name"]: item for item in discover_can()}.get(interface)
    if not verified:
        raise RuntimeError("Selected CAN interface disappeared.")

    if verified.get("bitrate") != bitrate:
        raise RuntimeError("CAN bitrate verification failed.")

    if operation == "set-bitrate":
        if verified.get("state") == "UP":
            raise RuntimeError(
                "Bitrate was set, but the interface unexpectedly became UP."
            )
    elif verified.get("state") != "UP":
        raise RuntimeError("CAN interface did not reach the UP state.")

    return {
        "success": True,
        "operation": operation,
        "interface": interface,
        "bitrate": bitrate,
        "state": verified["state"],
        "can_state": verified["can_state"],
        "changed": helper_result.get("changed", True),
        "message": helper_result.get("message", "CAN operation verified.")
    }


def set_can_bitrate(interface, bitrate):
    """Set the selected CAN interface bitrate without activating it."""
    return _run_can_operation("set-bitrate", interface, bitrate)


def activate_can(interface, bitrate):
    """Activate the selected interface only at its already-configured bitrate."""
    return _run_can_operation("activate", interface, bitrate)


def validate(device, config):
    errors, warnings = [], []
    if not isinstance(config, dict):
        return ["Configuration must be a JSON object."], warnings

    if config.get("device_type") != device:
        errors.append("Device type mismatch.")
    if not isinstance(config.get("name"), str) or not config["name"].strip():
        errors.append("Device name is required.")

    connection = config.get("connection")
    if not isinstance(connection, dict):
        return errors + ["Connection settings are missing."], warnings

    if device == "AVL733":
        port = connection.get("port")
        if not isinstance(port, str):
            errors.append("Serial port must be a text path.")
        elif not port.strip():
            warnings.append("Serial port not configured yet.")
        elif not port.startswith("/"):
            errors.append("Enter an absolute Linux serial port path.")
        elif not Path(port).exists():
            warnings.append(f"Serial port currently unavailable: {port}")

        if connection.get("baud_rate") not in (
            300, 600, 1200, 2400, 4800, 9600, 19200,
            38400, 57600, 115200
        ):
            errors.append("Unsupported baud rate.")
        if connection.get("data_bits") not in (7, 8):
            errors.append("Data bits must be 7 or 8.")
        if connection.get("parity") not in ("none", "even", "odd"):
            errors.append("Invalid parity.")
        if connection.get("stop_bits") not in (1, 2):
            errors.append("Stop bits must be 1 or 2.")

    elif device == "SGX-BLD1":
        interface = connection.get("interface")
        if not isinstance(interface, str) or not re.fullmatch(
            r"[A-Za-z0-9_.-]+", interface
        ):
            errors.append("Invalid CAN interface name.")
        elif interface not in {
            item["name"] for item in discover_can()
        }:
            warnings.append(f"CAN interface currently unavailable: {interface}")

        can_id = connection.get("can_id")
        if isinstance(can_id, bool) or not isinstance(can_id, int):
            errors.append("CAN ID must be an integer.")
        elif not 0 <= can_id <= 0x7FF:
            errors.append("CAN ID must be between 0 and 2047.")

        bitrate = connection.get("bitrate")
        allowed_bitrates = (
            10000, 20000, 50000, 100000, 125000,
            250000, 500000, 800000, 1000000
        )
        if isinstance(bitrate, bool) or not isinstance(bitrate, int):
            errors.append("CAN bitrate must be an integer.")
        elif bitrate not in allowed_bitrates:
            errors.append("Unsupported CAN bitrate.")

    prefix = config.get("epics", {}).get("pv_prefix")
    if not isinstance(prefix, str) or not prefix.strip():
        errors.append("EPICS PV prefix is required.")

    return errors, warnings


def save(device, config):
    errors, warnings = validate(device, config)
    if errors:
        raise ValueError("; ".join(errors))

    STORE.mkdir(parents=True, exist_ok=True)
    target = path_for(device)
    fd, temp_name = tempfile.mkstemp(dir=STORE, prefix=target.name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(config, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        Path(temp_name).unlink(missing_ok=True)
        raise

    return {"saved_to": str(target), "pending_restart": True,
            "warnings": warnings}


def initialize():
    STORE.mkdir(parents=True, exist_ok=True)
    result = {}
    for device, template in DEFAULTS.items():
        target = path_for(device)
        if target.exists():
            result[device] = "already exists; left unchanged"
        else:
            outcome = save(device, copy.deepcopy(template))
            result[device] = outcome
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "discover", "show", "validate"))
    parser.add_argument("device", nargs="?", choices=tuple(DEFAULTS))
    args = parser.parse_args()

    if args.command == "init":
        print(json.dumps(initialize(), indent=2))
    elif args.command == "discover":
        print(json.dumps(discover(), indent=2))
    else:
        if not args.device:
            parser.error(f"{args.command} requires a device type")
        target = path_for(args.device)
        if not target.exists():
            parser.error("Configuration not initialized; run init first")
        config = json.loads(target.read_text(encoding="utf-8"))
        if args.command == "show":
            print(json.dumps(config, indent=2))
        else:
            errors, warnings = validate(args.device, config)
            print(json.dumps({
                "valid": not errors, "errors": errors,
                "warnings": warnings
            }, indent=2))
            if errors:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
