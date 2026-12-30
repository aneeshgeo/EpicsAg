#!/usr/bin/env python3
"""Local HTTP API for the EPICSAG Device Configuration Manager."""

import json
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import device_config_manager as manager

HOST = "127.0.0.1"
PORT = 8765
MAX_BODY = 65536


class APIHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/")

        if path == "/api/discover":
            self.send_json(200, manager.discover())
            return

        parts = path.split("/")
        if len(parts) == 4 and parts[1:3] == ["api", "config"]:
            device = parts[3]
            if device not in manager.DEFAULTS:
                self.send_json(404, {"error": "Unsupported device"})
                return

            target = manager.path_for(device)
            if not target.exists():
                self.send_json(404, {"error": "Configuration not initialized"})
                return

            try:
                config = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                self.send_json(500, {"error": str(exc)})
                return

            errors, warnings = manager.validate(device, config)
            self.send_json(200, {
                "config": config,
                "valid": not errors,
                "errors": errors,
                "warnings": warnings
            })
            return

        self.send_json(404, {"error": "Unknown endpoint"})

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/")

        if path == "/api/auth/test":
            try:
                proc = subprocess.run(
                    [
                        "/usr/bin/pkexec",
                        "/usr/local/sbin/epicsag-can-config",
                        "set-bitrate",
                        "eth0",
                        "500000"
                    ],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=False
                )
            except subprocess.TimeoutExpired:
                self.send_json(504, {
                    "success": False,
                    "error": "Administrator authentication timed out"
                })
                return
            except OSError as exc:
                self.send_json(500, {
                    "success": False,
                    "error": "Could not start PolicyKit helper: %s" % exc
                })
                return

            if proc.returncode == 126:
                self.send_json(403, {
                    "success": False,
                    "error": "Administrator authentication was cancelled or denied."
                })
                return

            try:
                helper_result = json.loads(proc.stdout.strip())
            except (json.JSONDecodeError, AttributeError):
                helper_result = {}

            if (
                proc.returncode == 1
                and helper_result.get("success") is False
                and helper_result.get("error") == "Invalid CAN interface name"
            ):
                self.send_json(200, {
                    "success": True,
                    "message": "Dedicated PolicyKit authentication succeeded.",
                    "helper_test": "Expected invalid-interface rejection received.",
                    "hardware_changed": False
                })
                return

            detail = (
                helper_result.get("error")
                or proc.stderr.strip()
                or proc.stdout.strip()
                or "Unexpected helper response"
            )
            self.send_json(403, {
                "success": False,
                "error": "Dedicated PolicyKit test failed: %s" % detail,
                "returncode": proc.returncode
            })
            return


        if path in {"/api/can/set-bitrate", "/api/can/activate"}:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self.send_json(400, {"error": "Invalid Content-Length"})
                return

            if length <= 0 or length > MAX_BODY:
                self.send_json(413, {
                    "error": "Request body missing or too large"
                })
                return

            try:
                request = json.loads(self.rfile.read(length))
            except (json.JSONDecodeError, UnicodeDecodeError):
                self.send_json(400, {"error": "Invalid JSON"})
                return

            if not isinstance(request, dict) or set(request) != {
                "interface", "bitrate"
            }:
                self.send_json(400, {
                    "error": "Request must contain only interface and bitrate"
                })
                return

            try:
                if path == "/api/can/set-bitrate":
                    result = manager.set_can_bitrate(
                        request["interface"], request["bitrate"]
                    )
                else:
                    result = manager.activate_can(
                        request["interface"], request["bitrate"]
                    )
            except ValueError as exc:
                self.send_json(400, {"success": False, "error": str(exc)})
                return
            except RuntimeError as exc:
                self.send_json(503, {"success": False, "error": str(exc)})
                return

            self.send_json(200, result)
            return

        parts = path.split("/")

        if len(parts) != 4 or parts[1:3] != ["api", "config"]:
            self.send_json(404, {"error": "Unknown endpoint"})
            return

        device = parts[3]
        if device not in manager.DEFAULTS:
            self.send_json(404, {"error": "Unsupported device"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "Invalid Content-Length"})
            return

        if length <= 0 or length > MAX_BODY:
            self.send_json(413, {"error": "Request body missing or too large"})
            return

        try:
            config = json.loads(self.rfile.read(length))
            outcome = manager.save(device, config)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "Invalid JSON"})
            return
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})
            return
        except (OSError, TypeError) as exc:
            self.send_json(500, {"error": str(exc)})
            return

        self.send_json(200, {
            "success": True,
            "device": device,
            "pending_restart": outcome["pending_restart"],
            "saved_to": outcome["saved_to"],
            "warnings": outcome["warnings"]
        })


    def log_message(self, fmt, *args):
        print("[DeviceManager API] " + fmt % args, flush=True)


if __name__ == "__main__":
    manager.initialize()
    server = ThreadingHTTPServer((HOST, PORT), APIHandler)
    print(f"DeviceManager API listening on http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\\nDeviceManager API stopping.")
    finally:
        server.server_close()
