#!../../bin/linux-x86_64/avl733

< envPaths

cd "${TOP}"

# StreamDevice protocol directory
epicsEnvSet("STREAM_PROTOCOL_PATH","$(TOP)/protocols")

# Load database definitions and register support
dbLoadDatabase "dbd/avl733.dbd"
avl733_registerRecordDeviceDriver pdbbase

# Configure AVL 733S serial connection
drvAsynSerialPortConfigure("AVL733","/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_BG009W8V-if00-port0",0,0,0)

# Serial communication: 9600, 8-N-1
asynSetOption("AVL733",-1,"baud","9600")
asynSetOption("AVL733",-1,"bits","8")
asynSetOption("AVL733",-1,"parity","none")
asynSetOption("AVL733",-1,"stop","1")
asynSetOption("AVL733",-1,"clocal","Y")
asynSetOption("AVL733",-1,"crtscts","N")

# Load AVL 733S read-only database
dbLoadRecords("db/avl733.db")

cd "${TOP}/iocBoot/${IOC}"

iocInit
# AVL733 serial TX/RX logging
asynSetTraceFile("AVL733",0,"/home/epics/avl733/logs/avl733_serial.log")
asynSetTraceMask("AVL733",0,"error+driver")
asynSetTraceIOMask("AVL733",0,"ascii+escape")
asynSetTraceInfoMask("AVL733",0,"time+port")
