#!/usr/bin/env python3
"""
Reusable AVL733 serial simulator.

Uses a virtual serial port created by socat.
No physical AVL733 instrument is required.
"""

import argparse
import os
import select
import signal
import sys
import time
import tty
from datetime import datetime

STX = b"\x02"
ETX = b"\x03"
running = True


class AVL733Simulator:
    def __init__(self, args):
        self.level = args.level
        self.rate = args.rate
        self.sensor = args.sensor
        self.temperature = args.temperature
        self.voltage = args.voltage

        # Synthetic ASER fields: replaceable test values.
        self.aser_number = "2"
        self.aser_consumption = "5.00"
        self.aser_time = "5.0"

        # Measurement response values.
        self.result_number = 5
        self.result_rate = -0.002
        self.result_time = 5.0
        self.result_consumption = -0.005

        # Simulated operating states.
        self.control_mode = "SREM"
        self.measurement_mode = "SMES"
        self.filling_valve = "SAVZ"
        self.bypass_valve = "SBVZ"

        # Simulated setpoints.
        self.param_count = 1
        self.param_time = 5.0
        self.param_weight = 50

    def handle(self, request):
        fields = request.strip().split()

        if not fields:
            return "ERR 1 EMPTY_COMMAND"

        command = fields[0].upper()

        if command == "AKEN":
            return "AKEN 0 733S V1.60"

        if command == "ASTZ":
            return (
                f"ASTZ 0 {self.control_mode} "
                f"{self.measurement_mode} "
                f"{self.filling_valve} {self.bypass_valve}"
            )

        if command == "ASTF":
            return "ASTF 0 NONE"

        if command == "ASER":
            return (
                f"ASER 0 N N {self.level:.2f} {self.rate:.3f} "
                f"{self.aser_number} {self.aser_consumption} "
                f"{self.aser_time} {self.sensor:.5f} "
                f"{self.temperature:.2f} {self.voltage:.1f}"
            )

        if command == "ABEW":
            return "ABEW 0 5 0.002 0.012 -0.005 0.0065"

        if command == "AERG":
            return (
                f"AERG 0 {self.result_number} "
                f"{self.result_rate:.3f} "
                f"{self.result_time:.1f} "
                f"{self.result_consumption:.3f}"
            )

        if command == "AMES":
            return f"AMES 0 1 {self.level:.2f}"

        if command == "AMPA":
            return (
                f"AMPA 0 {self.param_count} "
                f"{self.param_time:.1f} {self.param_weight}"
            )

        if command == "EMPA":
            if len(fields) >= 4:
                try:
                    self.param_count = int(fields[1])
                    self.param_time = float(fields[2])
                    self.param_weight = int(fields[3])
                    return "EMPA 0"
                except ValueError:
                    return "EMPA 1"
            return "EMPA 1"

        if command == "AWRT":
            return (
                f"AWRT 0 {self.level:.2f} {self.rate:.3f} "
                f"{self.aser_number} {self.aser_consumption} "
                f"{self.aser_time}"
            )

        if command == "AIMW":
            return "AIMW 0 0.078 5.0 0.005"

        if command == "AIMG":
            return "AIMG 0 0.078 60.0 5.000"

        if command == "SREM":
            self.control_mode = "SREM"
            return "SREM 0"

        if command == "SMAN":
            self.control_mode = "SMAN"
            return "SMAN 0"

        if command == "SMES":
            self.measurement_mode = "SMES"
            return "SMES 0"

        if command == "STBY":
            self.measurement_mode = "STBY"
            return "STBY 0"

        if command == "SINT":
            self.measurement_mode = "SINT"
            return "SINT 0"

        if command == "SMIS":
            self.measurement_mode = "SMES"
            return "SMIS 0"

        if command == "SMZV":
            self.measurement_mode = "SMZV"
            return "SMZV 0"

        return f"ERR 1 UNKNOWN_COMMAND_{command}"


def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    print(f"{timestamp} {message}", flush=True)


def write_frame(fd, response):
    data = STX + b" " + response.encode("ascii") + ETX
    remaining = memoryview(data)

    while remaining:
        written = os.write(fd, remaining)
        remaining = remaining[written:]


def process_frame(fd, frame, simulator):
    start = frame.find(STX)
    end = frame.find(ETX)

    if start < 0 or end < 0 or end <= start:
        return

    request = frame[start + 1:end].decode(
        "ascii", errors="replace"
    ).strip()

    if not request:
        return

    response = simulator.handle(request)

    log(f"IOC -> SIM: {request}")
    log(f"SIM -> IOC: {response}")

    write_frame(fd, response)


def stop_handler(signum, frame):
    global running
    running = False


def main():
    parser = argparse.ArgumentParser(
        description="AVL733 virtual serial simulator"
    )
    parser.add_argument("--port", default="/tmp/avl733-sim")
    parser.add_argument("--level", type=float, default=353.60)
    parser.add_argument("--rate", type=float, default=-0.006)
    parser.add_argument("--sensor", type=float, default=-3.06611)
    parser.add_argument("--temperature", type=float, default=23.91)
    parser.add_argument("--voltage", type=float, default=24.1)

    args = parser.parse_args()
    simulator = AVL733Simulator(args)

    signal.signal(signal.SIGINT, stop_handler)
    signal.signal(signal.SIGTERM, stop_handler)

    try:
        fd = os.open(args.port, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(fd)
    except OSError as exc:
        print(f"Cannot open virtual serial port {args.port}: {exc}")
        print("Check that socat is running and the port exists.")
        return 1

    print("======================================")
    print("       AVL733 SERIAL SIMULATOR")
    print("======================================")
    print(f"Virtual port : {args.port}")
    print(f"Level        : {args.level:.2f} g")
    print(f"Temperature  : {args.temperature:.2f}")
    print(f"Voltage      : {args.voltage:.1f}")
    print("Waiting for IOC commands...")
    print("Press Ctrl+C to stop.")
    print("======================================")

    buffer = bytearray()

    try:
        while running:
            readable, _, _ = select.select([fd], [], [], 1.0)

            if not readable:
                continue

            try:
                data = os.read(fd, 4096)
            except OSError as exc:
                log(f"Serial read error: {exc}")
                break

            if not data:
                continue

            buffer.extend(data)

            while ETX in buffer:
                end = buffer.index(ETX)
                frame = bytes(buffer[:end + 1])
                del buffer[:end + 1]

                process_frame(fd, frame, simulator)

            if len(buffer) > 8192:
                log("Warning: oversized incomplete frame discarded")
                buffer.clear()

    finally:
        os.close(fd)
        print("\nAVL733 simulator stopped.", flush=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
