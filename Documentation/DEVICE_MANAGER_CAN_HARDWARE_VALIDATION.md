# EPICSAG Device Manager — CAN Hardware Validation

**Validation date:** 30 December 2026

**Platform:** Linux Mint 22.3 running in VirtualBox
**Hardware:** Kvaser USBcan Pro HS/HS
**USB ID:** `0bfd:0018`
**CAN bitrate tested:** 500000 bit/s
**Phoebus display:** `Devices/DeviceManager/phoebus/displays/SGX_BLD1_Config.bob`

## 1. Purpose

This validation records the Device Manager's two-step SocketCAN
configuration workflow, operated through the Phoebus configuration display.

The workflow separates bitrate configuration from interface activation.
The user can configure the selected CAN interface first and activate it
as a separate operation.

## 2. User interface

The SGX-BLD1 configuration display provides:

- Refresh CAN Interfaces
- CAN interface selection
- CAN bitrate selection
- Set CAN Bitrate
- Activate CAN Interface

The display sends requests to the local Device Manager API at
`127.0.0.1:8765`.

## 3. Operation behaviour

### Set CAN Bitrate

API endpoint: `POST /api/can/set-bitrate`

- Requires a selected CAN interface and supported bitrate.
- Requires administrator authentication through PolicyKit.
- Refuses to configure an interface that is UP.
- Configures the selected interface bitrate while it is DOWN.
- Verifies the resulting bitrate and confirms the interface remains DOWN.
- Does not activate the interface.

If the `ip` command reports an error, the helper inspects the actual
interface state before deciding whether the operation succeeded. Success
is reported only when the requested bitrate is verified and the interface
remains DOWN.

### Activate CAN Interface

API endpoint: `POST /api/can/activate`

- Requires a selected CAN interface and requested bitrate.
- Requires administrator authentication through PolicyKit.
- Checks that the interface already has the requested bitrate.
- Refuses to activate the interface if its bitrate does not match.
- Brings the selected interface UP without changing its bitrate.
- Verifies that the interface is UP at the requested bitrate.
- Treats an already-UP interface at the requested bitrate as success.

## 4. Safety and validation

The privileged helper is installed at:

`/usr/local/sbin/epicsag-can-config`

The backend validates the operation, interface name and allowed bitrate.
The helper independently validates the selected SocketCAN interface and
restricts changes to that selected interface.

The two operations are deliberately separate. The activation operation
does not configure or modify the bitrate. The bitrate operation does not
activate the interface.

## 5. Physical hardware test results

The following operations were completed through the Phoebus display:

| Test | Interface | Requested bitrate | Result |
|---|---|---:|---|
| Set CAN Bitrate | `can1` | 500000 bit/s | PASS |
| Activate CAN Interface | `can1` | 500000 bit/s | PASS |

After activation, the Device Manager discovery endpoint reported `can1`
as available and UP, with bitrate 500000 bit/s and CAN state ERROR-ACTIVE.

The final read-only interface snapshot reported:

| Interface | Administrative state | Bitrate | CAN state |
|---|---|---:|---|
| `can0` | UP | 500000 bit/s | ERROR-ACTIVE |
| `can1` | UP | 500000 bit/s | ERROR-ACTIVE |

The `can0` row records the final observed state; the two-button operation
test described above was performed on `can1`.

## 6. Software checks

The following checks passed:

- Python syntax compilation for the Device Manager manager, API and helper.
- XML parsing of `SGX_BLD1_Config.bob`.
- Device Manager API discovery of both CAN interfaces.
- SHA-256 comparison of the repository helper and installed helper.
  Both reported:

  `cdbae3717de5f63e6de7cbdeec21233a3508fd52912bd22309e556c171a07bbe`

## 7. API process

The Device Manager API was restarted after the helper update and was
confirmed listening on `127.0.0.1:8765`.

## 8. Validation scope

This record confirms the two-button bitrate configuration and activation
workflow on the connected Kvaser hardware for `can1` at 500000 bit/s.

It does not claim validation of every supported bitrate, every CAN
adapter, or CAN application-level communication with the SGX-BLD1 sensor.
