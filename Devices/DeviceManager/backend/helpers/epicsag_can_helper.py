#!/usr/bin/python3
"""Restricted SocketCAN bitrate and activation helper."""

import json
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_BITRATES = {
    10000, 20000, 50000, 100000, 125000,
    250000, 500000, 800000, 1000000
}


def run_ip(*args):
    command = ["/usr/sbin/ip", *args]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=10,
        check=False
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "No error details").strip()
        raise RuntimeError(
            "Command failed (exit %s): %s: %s"
            % (result.returncode, " ".join(command), detail)
        )
    return result


def inspect(interface):
    result = run_ip("-j", "-details", "link", "show", "dev", interface)
    links = json.loads(result.stdout)
    if len(links) != 1:
        raise RuntimeError("Could not identify exactly one interface")

    link = links[0]
    data = link.get("linkinfo", {}).get("info_data", {})
    bitrate = data.get("bittiming", {}).get("bitrate")

    return {
        "interface": interface,
        "state": link.get("operstate", "UNKNOWN"),
        "can_state": data.get("state", "unknown"),
        "bitrate": bitrate
    }


def main():
    if len(sys.argv) != 4:
        raise ValueError(
            "Expected operation, interface and bitrate"
        )

    operation, interface, bitrate_text = sys.argv[1:]

    if operation not in {"set-bitrate", "activate"}:
        raise ValueError("Invalid CAN operation")

    if not re.fullmatch(r"can[0-9]+", interface):
        raise ValueError("Invalid CAN interface name")

    try:
        bitrate = int(bitrate_text)
    except ValueError:
        raise ValueError("CAN bitrate must be an integer")

    if bitrate not in ALLOWED_BITRATES:
        raise ValueError("Unsupported CAN bitrate")

    interface_path = Path("/sys/class/net") / interface
    if not interface_path.exists():
        raise ValueError("CAN interface does not exist")

    type_path = interface_path / "type"
    if not type_path.exists() or type_path.read_text().strip() != "280":
        raise ValueError("Selected interface is not a CAN interface")

    current = inspect(interface)

    if operation == "set-bitrate":
        if current["state"] == "UP":
            raise RuntimeError(
                "Cannot set bitrate while the interface is UP. "
                "Take the selected interface DOWN first."
            )

        changed = current["bitrate"] != bitrate
        command_error = None

        if changed:
            try:
                run_ip(
                    "link", "set", "dev", interface,
                    "type", "can", "bitrate", str(bitrate)
                )
            except RuntimeError as exc:
                command_error = str(exc)

        # Verify the actual hardware state even if ip reported an error.
        verified = inspect(interface)

        if verified["state"] != "DOWN":
            raise RuntimeError(
                "Bitrate operation verification failed: interface is not DOWN: %s"
                % json.dumps(verified)
            )

        if verified["bitrate"] != bitrate:
            detail = "Bitrate verification failed: %s" % json.dumps(verified)
            if command_error:
                detail += "; original command error: " + command_error
            raise RuntimeError(detail)

        message = "CAN bitrate configured and verified. Interface remains DOWN."
        if command_error:
            message = (
                "Requested bitrate verified successfully despite an ip command "
                "error. Interface remains DOWN."
            )

        print(json.dumps({
            "success": True,
            "changed": changed,
            "message": message,
            **verified
        }))
        return

    # Activation never changes bitrate.
    if current["bitrate"] != bitrate:
        raise RuntimeError(
            "Configured bitrate is %s bit/s, not %s bit/s. "
            "Use Set CAN Bitrate first."
            % (current["bitrate"], bitrate)
        )

    if current["state"] == "UP":
        print(json.dumps({
            "success": True,
            "changed": False,
            "message": "Interface is already UP at the requested bitrate.",
            **current
        }))
        return

    run_ip("link", "set", "dev", interface, "up")

    verified = inspect(interface)
    if verified["state"] != "UP" or verified["bitrate"] != bitrate:
        raise RuntimeError(
            "Activation verification failed: %s"
            % json.dumps(verified)
        )

    print(json.dumps({
        "success": True,
        "changed": True,
        "message": "CAN interface activated at its configured bitrate.",
        **verified
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"success": False, "error": str(exc)}))
        sys.exit(1)
