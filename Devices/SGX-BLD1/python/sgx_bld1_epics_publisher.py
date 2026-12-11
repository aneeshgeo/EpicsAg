#!/usr/bin/env python3
"""Publish SGX-BLD1 CAN readings to an EPICS IOC using PyEPICS."""

import json
import time
from pathlib import Path

import can
import epics

CONFIG_FILE = Path(__file__).parent / "decoder" / "sgx_bld1.json"

with CONFIG_FILE.open("r", encoding="utf-8") as f:
    cfg = json.load(f)

can_config = cfg["can"]
signals = cfg["signals"]
pv_names = cfg["epics"]["pvs"]

CAN_INTERFACE = can_config["interface"]
CAN_ID = can_config["id"]

# Match each configured signal to its EPICS PV.
pv_objects = {
    key: epics.PV(name, connection_timeout=3)
    for key, name in pv_names.items()
}

print("=" * 60)
print("SGX-BLD1 CAN-to-EPICS publisher")
print(f"CAN interface: {CAN_INTERFACE}")
print(f"CAN ID: {CAN_ID} (0x{CAN_ID:X})")
print("=" * 60)

# Verify that every expected PV is available before opening CAN.
for key, pv in pv_objects.items():
    if not pv.wait_for_connection(timeout=3):
        raise RuntimeError(
            f"Cannot connect to PV {pv.pvname}. "
            "Check that the SGX IOC is running and CA is configured."
        )
    print(f"Connected: {pv.pvname}")

bus = None

try:
    bus = can.interface.Bus(
        channel=CAN_INTERFACE,
        interface="socketcan",
    )

    print("\nListening for matching CAN frames. Press Ctrl+C to stop.")

    while True:
        msg = bus.recv(timeout=1.0)

        if msg is None:
            continue

        if msg.arbitration_id != CAN_ID:
            continue

        if msg.is_error_frame or len(msg.data) < 8:
            print("Skipping invalid or short CAN frame.")
            continue

        d = msg.data

        # These conversions follow the current JSON configuration.
        # Confirm all scales and offsets against the sensor protocol.
        temp_cfg = signals["temperature"]
        temperature = d[temp_cfg["byte"]] + temp_cfg["offset"]

        h2_cfg = signals["hydrogen"]
        hydrogen_raw = (
            (d[h2_cfg["msb"]] << 8) | d[h2_cfg["lsb"]]
        )
        hydrogen = hydrogen_raw * h2_cfg["scale"]

        volt_cfg = signals["voltage"]
        voltage = d[volt_cfg["byte"]] * volt_cfg["scale"]

        hum_cfg = signals["humidity"]
        humidity = d[hum_cfg["byte"]] * hum_cfg["scale"]

        roll_cfg = signals["roll_counter"]
        roll_counter = d[roll_cfg["byte"]]

        values = {
            "temperature": temperature,
            "hydrogen": hydrogen,
            "voltage": voltage,
            "humidity": humidity,
            "roll_counter": roll_counter,
        }

        # Write only to the five SGX PVs configured in the JSON file.
        for key, value in values.items():
            result = pv_objects[key].put(
                value, wait=True, timeout=2
            )
            if result is False:
                raise RuntimeError(
                    f"EPICS write failed for {pv_names[key]}"
                )

        print(
            f"TEMP={temperature:.1f} C | "
            f"H2={hydrogen:.2f}% | "
            f"VOLT={voltage:.1f} V | "
            f"RH={humidity:.1f}% | "
            f"ROLL={roll_counter}"
        )

except KeyboardInterrupt:
    print("\nPublisher stopped by user.")

finally:
    if bus is not None:
        bus.shutdown()

    for pv in pv_objects.values():
        pv.disconnect()

    print("CAN bus and PV connections closed.")
