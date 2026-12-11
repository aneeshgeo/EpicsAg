#!/usr/bin/env python3

import json
from pathlib import Path

import can

# --------------------------------------------------
# Load configuration
# --------------------------------------------------

CONFIG_FILE = Path(__file__).parent / "sgx_bld1.json"

with open(CONFIG_FILE, "r") as f:
    cfg = json.load(f)

CAN_INTERFACE = cfg["can"]["interface"]
CAN_ID = cfg["can"]["id"]

signals = cfg["signals"]

print("=" * 60)
print(f"Device       : {cfg['device']}")
print(f"CAN Interface: {CAN_INTERFACE}")
print(f"CAN ID       : {CAN_ID} (0x{CAN_ID:X})")
print("=" * 60)

# --------------------------------------------------
# Open CAN interface
# --------------------------------------------------

bus = can.interface.Bus(
    channel=CAN_INTERFACE,
    interface="socketcan"
)

print("Listening...\n")
while True:

    msg = bus.recv()

    if msg is None:
        continue

    if msg.arbitration_id != CAN_ID:
        continue

    d = msg.data

    # Temperature
    temp_cfg = signals["temperature"]

    temperature = (
        d[temp_cfg["byte"]]
        + temp_cfg["offset"]
    )

    # Hydrogen
    h2_cfg = signals["hydrogen"]

    hydrogen = (
        ((d[h2_cfg["msb"]] << 8)
         | d[h2_cfg["lsb"]])
        * h2_cfg["scale"]
    )

    # Voltage
    volt_cfg = signals["voltage"]

    voltage = (
        d[volt_cfg["byte"]]
        * volt_cfg["scale"]
    )

    # Humidity
    hum_cfg = signals["humidity"]

    humidity = (
        d[hum_cfg["byte"]]
        * hum_cfg["scale"]
    )

    # Roll Counter
    roll_cfg = signals["roll_counter"]

    roll_counter = d[roll_cfg["byte"]]

    print(
        f"TEMP={temperature:.1f}°C | "
        f"H2={hydrogen:.2f}% | "
        f"VOLT={voltage:.1f}V | "
        f"RH={humidity:.1f}% | "
        f"ROLL={roll_counter}"
    )
