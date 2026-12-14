#!/usr/bin/env python3
"""Hardware-independent SGX-BLD1 CAN frame decoder."""


def decode_frame(data, signals):
    """Decode an eight-byte CAN payload using the supplied signal config."""

    if len(data) < 8:
        raise ValueError(
            f"CAN payload must contain at least 8 bytes; received {len(data)}"
        )

    temp_cfg = signals["temperature"]
    temperature = (
        data[temp_cfg["byte"]] + temp_cfg["offset"]
    )

    h2_cfg = signals["hydrogen"]
    hydrogen_raw = (
        (data[h2_cfg["msb"]] << 8) | data[h2_cfg["lsb"]]
    )
    hydrogen = hydrogen_raw * h2_cfg["scale"]

    volt_cfg = signals["voltage"]
    voltage = data[volt_cfg["byte"]] * volt_cfg["scale"]

    hum_cfg = signals["humidity"]
    humidity = data[hum_cfg["byte"]] * hum_cfg["scale"]

    roll_cfg = signals["roll_counter"]
    roll_counter = data[roll_cfg["byte"]]

    return {
        "temperature": temperature,
        "hydrogen": hydrogen,
        "voltage": voltage,
        "humidity": humidity,
        "roll_counter": roll_counter,
    }
