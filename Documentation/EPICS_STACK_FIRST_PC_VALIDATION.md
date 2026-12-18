# EPICS Stack – First-PC Installation and AVL733 Validation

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

The following work remains before declaring the installation fully validated for production hardware:

- Test the repository-built IOC against the physical AVL733 device.
- Verify physical serial communication using the production FTDI interface.
- Verify device readings and commands against the actual instrument.
- Confirm production alarm behavior with real device values.
- Verify production Phoebus connectivity using the intended production settings.

The physical AVL733 hardware validation is not covered by the simulator test recorded here.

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
