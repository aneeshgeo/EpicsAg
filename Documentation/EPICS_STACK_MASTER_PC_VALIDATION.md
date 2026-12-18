# EPICS Stack – Master PC Installation and AVL733 Validation

**Validation date:** 18 December 2026
**Repository:** `aneeshgeo/EpicsAg`
**Branch:** `main`
**Validation type:** Repository build, simulated serial communication, IOC, Channel Access and Phoebus GUI.

---

## 1. Purpose

This document records the successful validation of the EPICS software stack built from the `EpicsAg` repository.

It describes two separate operating configurations:

1. **Production:** Physical AVL733 device, production IOC startup and production Phoebus settings.
2. **Test:** Virtual serial connection to the AVL733 simulator, isolated IOC and separate Phoebus settings.

The test configuration must not overwrite or replace the production configuration.

## 2. Software and repository layout

Repository:

```text
/home/epics/EpicsAg
```

Relevant directories:

```text
Support/
    epics-base/
    asyn/
    StreamDevice/
    phoebus/

Devices/
    AVL733/
        db/
        protocols/
        iocBoot/iocavl733/
        phoebus/displays/
        simulator/

Scripts/
Documentation/
```

The repository contains the EPICS Base source, support modules, device application, Phoebus source and installation/build scripts.

The repository-built Phoebus distribution used for this test was extracted to:

```text
/home/epics/phoebus-repo-test/product-6.0.0-SNAPSHOT/
```

## 3. Common AVL733 application assets

The following application assets are shared by production and simulator testing:

| Asset | Repository location |
|---|---|
| EPICS database | `Devices/AVL733/db/avl733.db` |
| StreamDevice protocols | `Devices/AVL733/protocols/` |
| IOC executable | `Devices/AVL733/bin/linux-x86_64/avl733` |
| Phoebus displays | `Devices/AVL733/phoebus/displays/` |
| Simulator | `Devices/AVL733/simulator/avl733_simulator.py` |

The database, protocol definitions and display files should remain consistent between test and production unless an intentional application change is being developed and validated.

The serial interface, Channel Access ports, logging destination and Phoebus settings are environment-specific.

## 4. Production configuration

### 4.1 Production IOC startup

File:

```text
Devices/AVL733/iocBoot/iocavl733/st.cmd
```

Physical serial device:

```text
/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_BG009W8V-if00-port0
```

Serial communication:

```text
Baud rate: 9600
Data bits: 8
Parity:    None
Stop bits: 1
```

Production IOC serial trace:

```text
/home/epics/avl733/logs/avl733_serial.log
```

The production startup file configures the physical FTDI interface. It must not be used for simulator testing.

### 4.2 Production Phoebus settings

File:

```text
/home/epics/.phoebus/settings.ini
```

Contents:

```ini
org.phoebus.pv.ca/addr_list=127.0.0.1:5064 127.0.0.1:5066
org.phoebus.pv.ca/auto_addr_list=false
org.phoebus.pv.ca/server_port=5064
```

The existing production Phoebus application was normally launched with application server port `4918`.

Do not replace this settings file with the simulator settings.

## 5. Isolated simulator test configuration

### 5.1 Virtual serial connection

The simulator test uses two virtual serial endpoints connected by `socat`:

```text
IOC
 |
 | /tmp/avl733-ioc
 |
 socat
 |
 | /tmp/avl733-sim
 |
AVL733 simulator
```

Neither endpoint is the physical FTDI serial device.

### 5.2 Start the virtual serial bridge

Open a dedicated terminal:

```bash
socat -d -d \
  PTY,link=/tmp/avl733-ioc,rawer \
  PTY,link=/tmp/avl733-sim,rawer
```

Keep this terminal open while testing.

### 5.3 Start the AVL733 simulator

Open another dedicated terminal:

```bash
cd /home/epics/EpicsAg/Devices/AVL733

python3 simulator/avl733_simulator.py \
  --port /tmp/avl733-sim
```

The simulator supports these options:

```text
--port
--level
--rate
--sensor
--temperature
--voltage
```

The default simulated ASER level is 353.60 g.

Keep the simulator running while the IOC and Phoebus are being tested.

### 5.4 Test IOC startup file

File:

```text
Devices/AVL733/iocBoot/iocavl733/test_simulator.cmd
```

This is a test-only startup file. It uses the virtual serial endpoint and a temporary log:

```text
/tmp/avl733_test_serial.log
```

The important configuration difference is:

```cpp
drvAsynSerialPortConfigure("AVL733","/tmp/avl733-ioc",0,0,0)
```

The test startup file loads the same database and uses the same protocol directory as production.

### 5.5 Start the test IOC

Open a separate terminal:

```bash
cd /home/epics/EpicsAg/Devices/AVL733/iocBoot/iocavl733

EPICS_CA_SERVER_PORT=5076 \
EPICS_CA_REPEATER_PORT=5077 \
EPICS_CA_AUTO_ADDR_LIST=NO \
EPICS_CA_ADDR_LIST=127.0.0.1 \
../../bin/linux-x86_64/avl733 test_simulator.cmd
```

Keep the IOC terminal open.

The test IOC must use the test startup file, not `st.cmd`.

### 5.6 Test Channel Access connectivity

In a separate terminal:

```bash
export EPICS_CA_SERVER_PORT=5076
export EPICS_CA_REPEATER_PORT=5077
export EPICS_CA_AUTO_ADDR_LIST=NO
export EPICS_CA_ADDR_LIST=127.0.0.1
```

Check the following PVs:

```bash
caget AVL733:DEVICE:ONLINE
caget AVL733:ASER:LEVEL
caget AVL733:ID
```

Recorded successful result:

```text
AVL733:DEVICE:ONLINE 1
AVL733:ASER:LEVEL 353.6
AVL733:ID 733S V1.60
```

A monitor test was also performed:

```bash
camonitor AVL733:ASER:LEVEL
```

The PV returned a timestamped value.

## 6. Test Phoebus configuration

### 6.1 Separate settings file

Test settings file:

```text
/home/epics/phoebus-repo-test/settings/settings.ini
```

Contents:

```ini
org.phoebus.pv.ca/addr_list=127.0.0.1:5076
org.phoebus.pv.ca/auto_addr_list=false
org.phoebus.pv.ca/server_port=5076
```

These settings direct Phoebus to the test IOC's Channel Access port.

### 6.2 Launch repository-built Phoebus

The extracted repository product is located at:

```text
/home/epics/phoebus-repo-test/product-6.0.0-SNAPSHOT
```

Launch it with a separate application server port:

```bash
APP=/home/epics/phoebus-repo-test/product-6.0.0-SNAPSHOT
SETTINGS=/home/epics/phoebus-repo-test/settings/settings.ini

java -Dfile.encoding=UTF-8 \
  -jar "$APP/product-6.0.0-SNAPSHOT.jar" \
  -server 5078 \
  -settings "$SETTINGS" \
  > /tmp/phoebus-repo-test.log 2>&1 &
```

The test application server port is `5078`. The Phoebus Channel Access settings use port `5076`.

The production Phoebus application server port remains `4918`.

### 6.3 Open the AVL733 monitor display

Open:

```text
/home/epics/EpicsAg/Devices/AVL733/phoebus/displays/AVL733_MonitorGUI.bob
```

The display opened successfully in the repository-built Phoebus application and showed the simulated device values.

## 7. Alarm-level and display verification

The simulator was restarted with different `--level` values while keeping the virtual serial bridge, test IOC and Phoebus connected.

The following five tests were completed:

| Simulated level | Expected state | Result |
|---:|---|---|
| 50 g | Low-low | PASS |
| 150 g | Low | PASS |
| 500 g | Normal | PASS |
| 1850 g | High | PASS |
| 1950 g | High-high | PASS |

All five alarm states and corresponding display colors were observed successfully.

**Alarm display verification: 5/5 passed.**

## 8. Configuration comparison

| Setting | Production | Simulator test |
|---|---|---|
| IOC startup | `st.cmd` | `test_simulator.cmd` |
| Serial interface | Physical FTDI device | `/tmp/avl733-ioc` |
| Serial baud rate | 9600 | 9600 |
| Data format | 8-N-1 | 8-N-1 |
| CA server port | 5064 | 5076 |
| CA repeater port | 5065 (existing production repeater) | 5077 |
| Phoebus CA address | `127.0.0.1:5064 127.0.0.1:5066` | `127.0.0.1:5076` |
| Phoebus CA server port setting | 5064 | 5076 |
| Phoebus application server port | 4918 | 5078 |
| Phoebus settings file | `/home/epics/.phoebus/settings.ini` | `/home/epics/phoebus-repo-test/settings/settings.ini` |
| Serial trace | `/home/epics/avl733/logs/avl733_serial.log` | `/tmp/avl733_test_serial.log` |
| Device | Physical AVL733 | AVL733 simulator |

The test IOC and its CA clients were configured with `EPICS_CA_REPEATER_PORT=5077`. The production environment retains its existing CA repeater configuration. The Phoebus address list explicitly identifies the CA server address and port used for the connection; the `server_port` setting is also retained in each settings file.

## 9. Production protection and safe operation

The following rules apply:

1. Never replace the production `st.cmd` with `test_simulator.cmd`.
2. Never change the physical FTDI device path to a virtual PTY in production configuration.
3. Keep test CA ports separate from production CA ports.
4. Keep test Phoebus settings separate from production Phoebus settings.
5. Do not write simulator logs into the production logging directory.
6. Keep the simulator, virtual serial bridge and test IOC in separate terminals.
7. Do not stop the production IOC or production CA repeater to perform simulator tests.
8. Do not assume a successful simulator test proves physical hardware communication.

When testing is finished, stop only the simulator test processes and the test Phoebus instance as appropriate. Do not terminate production IOC or production Phoebus processes.

## 10. Validation result

The following checks passed:

- Repository-built EPICS Base and support modules were available.
- Repository-built AVL733 IOC started successfully.
- Virtual serial communication worked.
- StreamDevice exchanged commands and responses with the simulator.
- Channel Access returned the expected PV values.
- Repository-built Phoebus launched with the separate test settings.
- AVL733 monitor display opened and showed live values.
- All five alarm levels and corresponding colors were verified.

**Overall result: PASS for repository software build and simulated AVL733 end-to-end validation.**

## 11. Remaining validation

The following additional work may be considered for future validation:

- Verify production alarm behavior across the full operating range using real device values.
- Perform any additional instrument command and setpoint tests required by the operating procedure.
- Repeat physical validation after significant IOC, protocol, or hardware changes.

The repository-built IOC has passed a separate physical communication test. See the Repository-Built AVL733 IOC Physical Hardware Validation section below.

---

## Appendix A – Test files and logs

Test-only IOC startup:

```text
Devices/AVL733/iocBoot/iocavl733/test_simulator.cmd
```

Test Phoebus settings:

```text
/home/epics/phoebus-repo-test/settings/settings.ini
```

Test IOC serial trace:

```text
/tmp/avl733_test_serial.log
```

Test Phoebus log:

```text
/tmp/phoebus-repo-test.log
```

Virtual serial endpoints:

```text
/tmp/avl733-ioc
/tmp/avl733-sim
```

These are test resources and must not be confused with production hardware configuration.
---

## Physical AVL733 Hardware Validation

**Validation date:** 18 December 2026
**Result:** PASS – production hardware communication and Phoebus display verified.

### 1. Purpose

This validation confirms communication between the physical AVL733S instrument and the existing production EPICS IOC, and verifies that the production Phoebus display presents the live measurement correctly.

This is separate from the virtual serial simulator test.

### 2. Production configuration

| Item | Configuration |
|---|---|
| Production IOC executable | `/home/epics/avl733/bin/linux-x86_64/avl733` |
| IOC startup file | `/home/epics/avl733/iocBoot/iocavl733/st.cmd` |
| IOC working directory | `/home/epics/avl733/iocBoot/iocavl733` |
| Serial device | `/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_BG009W8V-if00-port0` |
| Resolved serial device | `/dev/ttyUSB0` |
| Serial settings | 9600 baud, 8-N-1 |
| Production serial trace | `/home/epics/avl733/logs/avl733_serial.log` |

The production IOC process (PID 503405 during validation) owned `/dev/ttyUSB0`. The serial trace showed communication with the instrument, including its identification response.

**Important:** This physical test used the original production executable. The repository-built executable at `Devices/AVL733/bin/linux-x86_64/avl733` was not tested against the physical instrument.

### 3. Repeated PV read test

Three consecutive Channel Access read tests were performed.

| Test | DEVICE:ONLINE | ASER:LEVEL | ID |
|---|---:|---:|---|
| 1 | 1 | 561.25 g | 733S V1.60 |
| 2 | 1 | 561.28 g | 733S V1.60 |
| 3 | 1 | 561.25 g | 733S V1.60 |

All three tests completed successfully.

### 4. Live monitoring test

The following command was used:

`camonitor AVL733:DEVICE:ONLINE AVL733:ASER:LEVEL AVL733:ID`

Observed results:

- `AVL733:DEVICE:ONLINE` reported `1`.
- `AVL733:ID` reported `733S V1.60`.
- `AVL733:ASER:LEVEL` produced repeated live updates.
- The observed ASER range was 561.24–561.28 g.
- Updates were received at approximately 1–2 second intervals during the captured monitoring period.
- No communication timeout or disconnect appeared in the supplied output.

### 5. Production Phoebus verification

The existing production AVL733 Phoebus display was opened and checked against the live Channel Access values.

The display showed the device online and the ASER level at approximately 561 g. The user confirmed that the display was correct and its numerical value agreed with the live PV.

**Result: PASS.**

### 6. Validation summary

| Validation item | Result |
|---|---|
| Physical FTDI serial connection | PASS |
| Production IOC owns physical serial port | PASS |
| Instrument identification | PASS |
| Device online status | PASS |
| Repeated Channel Access reads | PASS |
| Live ASER monitoring | PASS |
| Production Phoebus display | PASS |

### 7. Scope and limitations

This test validates the physical AVL733 instrument using the existing production IOC and production Phoebus display.

It does not establish that the repository-built IOC executable has been tested against the physical instrument. That remains a separate task requiring a controlled test window and exclusive access to the physical serial port.

No production IOC restart, executable replacement, serial configuration change, or instrument setpoint write was performed as part of this validation.
---

## Repository-Built AVL733 IOC Physical Hardware Validation

**Validation date:** 18 December 2026
**Result:** PASS – repository-built IOC communicated successfully with the physical AVL733S instrument.

### 1. Purpose

This test verifies that the IOC executable built from the `EpicsAg` repository can communicate with the actual AVL733S instrument through the physical FTDI serial interface.

This is separate from the earlier physical validation using the original production IOC, and from the virtual serial simulator test.

### 2. Test isolation and configuration

The production IOC was temporarily stopped by the user to release the physical serial port. The simulator and its virtual serial processes were left running.

The repository-built IOC was launched from the repository application directory using a temporary startup file outside the repository.

| Item | Configuration |
|---|---|
| Repository | `/home/epics/EpicsAg` |
| Repository-built IOC executable | `Devices/AVL733/bin/linux-x86_64/avl733` |
| IOC working directory | `/home/epics/EpicsAg/Devices/AVL733/iocBoot/iocavl733` |
| Temporary startup file | `/tmp/avl733_physical_test.cmd` |
| Physical serial device | `/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_BG009W8V-if00-port0` |
| Resolved serial device | `/dev/ttyUSB0` |
| Serial settings | 9600 baud, 8-N-1 |
| Test CA server port | 5074 |
| Test CA repeater port | 5075 |
| Test serial trace | `/tmp/avl733_physical_test.log` |

The test IOC used the repository's IOC database and StreamDevice protocol files. The temporary startup file and serial log were kept under `/tmp`; no production startup files or repository configuration files were changed for this test.

The test IOC startup completed successfully using EPICS Base `R7.0.10.1-DEV`, and reported `iocRun: All initialization complete`.

The instrument was initially powered off. The user powered it on before the physical communication checks.

### 3. Instrument identification and repeated PV reads

The repository-built IOC identified the instrument as `733S V1.60` and reported the device online.

The first successful physical measurement was:

| PV | Observed value |
|---|---|
| `AVL733:ID` | `733S V1.60` |
| `AVL733:DEVICE:ONLINE` | `1` |
| `AVL733:ASER:LEVEL` | `561.61 g` |

Five repeated ASER reads returned:

| Test | ASER:LEVEL |
|---|---:|
| 1 | 561.58 g |
| 2 | 561.53 g |
| 3 | 561.51 g |
| 4 | 561.59 g |
| 5 | 561.62 g |

The repeated readings were consistent with a stable live instrument measurement.

### 4. Live Channel Access monitoring

A 10-second monitoring test was performed using the repository-built IOC.

Observed ASER updates included:

`561.57, 561.54, 561.52, 561.55, 561.57, 561.61, 561.58, 561.56 g`

During the monitoring test:

- `AVL733:DEVICE:ONLINE` remained `1`.
- `AVL733:ID` reported `733S V1.60`.
- `AVL733:ASER:LEVEL` continued to update.
- No communication errors or disconnects were observed in the captured output.

### 5. Serial communication trace

The isolated test log was written to:

`/tmp/avl733_physical_test.log`

The captured trace was approximately 617 KB. It contained bidirectional serial communication and valid instrument responses, including:

`AKEN 0 733S V1.60`

This provides additional evidence that the repository-built IOC exchanged commands and responses with the physical instrument.

### 6. Production IOC restoration

After the repository-built IOC test, the test IOC was stopped cleanly. The physical serial port was released.

The original production IOC was then restarted using its existing executable and startup configuration. Its identity and live PVs were checked again:

| PV | Production IOC result |
|---|---|
| `AVL733:ID` | `733S V1.60` |
| `AVL733:DEVICE:ONLINE` | `1` |
| `AVL733:ASER:LEVEL` | `561.65 g` |

Process inspection confirmed that the running production IOC was the original executable:

`/home/epics/avl733/bin/linux-x86_64/avl733`

Its working directory was the original production IOC directory:

`/home/epics/avl733/iocBoot/iocavl733`

The production IOC owned `/dev/ttyUSB0` after restoration.

### 7. Validation summary

| Validation item | Result |
|---|---|
| Repository-built IOC startup | PASS |
| Physical FTDI serial connection | PASS |
| Instrument identification | PASS |
| Device online status | PASS |
| Repeated physical ASER reads | PASS |
| Live Channel Access monitoring | PASS |
| Bidirectional serial trace | PASS |
| Test IOC shutdown and serial port release | PASS |
| Original production IOC restored | PASS |
| Production IOC physical communication after restoration | PASS |

**Overall result: PASS – the repository-built AVL733 IOC executable has been validated against the physical AVL733S instrument.**

### 8. Scope and limitations

This test establishes that the repository-built IOC can start, communicate with the physical instrument, identify it, and acquire live ASER measurements.

The test did not perform instrument setpoint writes. It did not replace or modify the original production IOC executable, production startup file, production serial configuration, or production log.

The test used isolated Channel Access ports and temporary test files. The original production IOC was restarted after the test and verified to be communicating with the instrument.

This repository-built IOC test did not include a separate Phoebus validation session. The earlier production Phoebus display verification is documented in the preceding Physical AVL733 Hardware Validation section.
