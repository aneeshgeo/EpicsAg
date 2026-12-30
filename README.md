# EPICS Instrument Control and Laboratory Development

Central repository for EPICS-based instrument integration, control systems,
data acquisition, monitoring and Phoebus operator interfaces.

## Repository Structure

- Devices/       Individual instrument and device projects
- Support/       EPICS Base, support modules and Phoebus source
- Documentation/ Technical documentation and development notes
- [Device Manager CAN Hardware Validation](Documentation/DEVICE_MANAGER_CAN_HARDWARE_VALIDATION.md) – Phoebus two-step SocketCAN bitrate configuration and activation validated on Kvaser hardware.
- [AVL733 VM Simulator – How to Run](Documentation/AVL733_VM_SIMULATOR_HOW_TO_RUN.txt) – Instructions for starting the AVL733 simulator, EPICS IOC, Phoebus GUI and verifying Channel Access communication in a VirtualBox VM
- Scripts/       Shared utilities and automation scripts

## Devices

- AVL733/        AVL733S Fuel Balance Monitor
- SGX-BLD1/      SGX BLD1 Gas Sensor and CAN Integration

## Additional Instrument Displays

- AVL415 Phoebus displays are preserved in Support/phoebus.

## Development Environment

- EPICS Base
- asyn
- StreamDevice
- Phoebus
- Python
- CAN / SocketCAN

## Version Control

Git is used for local version control.
GitHub is used for remote storage, collaboration and project history.

## Important

Production IOC configurations must be protected.
Experimental changes should be developed and tested separately.
