#!/usr/bin/env python3

import subprocess
import json
import sys


INTERFACE = "can0"


def run_command(cmd):
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )
    return result


def interface_exists(interface):

    result = run_command(
        ["ip", "link", "show", interface]
    )

    return result.returncode == 0


def get_can_details(interface):

    result = run_command(
        ["ip", "-details", "link", "show", interface]
    )

    return result.stdout


def is_interface_up(details):

    return (
        "state UP" in details and
        "ERROR-ACTIVE" in details
    )


def bring_up(interface):

    result = run_command(
        ["sudo", "ip", "link", "set", interface, "up"]
    )

    return result.returncode == 0


def main():

    print("=" * 60)
    print("CAN Interface Diagnostic")
    print("=" * 60)

    if not interface_exists(INTERFACE):
        print(f"ERROR: {INTERFACE} does not exist")
        sys.exit(1)

    details = get_can_details(INTERFACE)

    print(details)

    if is_interface_up(details):
        print(f"\n✅ {INTERFACE} is operational")
        return

    print(f"\n⚠ {INTERFACE} is not fully up")

    print("Attempting to bring interface up...")

    if bring_up(INTERFACE):

        details = get_can_details(INTERFACE)

        print(details)

        if is_interface_up(details):

            print(
                f"\n✅ {INTERFACE} successfully activated"
            )

        else:

            print(
                f"\n⚠ {INTERFACE} still not active"
            )

    else:

        print(
            f"\n❌ Failed to activate {INTERFACE}"
        )


if __name__ == "__main__":
    main()
