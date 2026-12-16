cd "/home/epics/EpicsAg/Devices/AVL733"

epicsEnvSet("STREAM_PROTOCOL_PATH","/home/epics/EpicsAg/Devices/AVL733/protocols")

dbLoadDatabase "dbd/avl733.dbd"
avl733_registerRecordDeviceDriver pdbbase

epicsEnvSet("AVL733_TEST_PORT","/dev/pts/3")
drvAsynSerialPortConfigure("AVL733","$(AVL733_TEST_PORT)",0,0,0)
asynSetOption("AVL733",0,"baud","9600")
asynSetOption("AVL733",0,"bits","8")
asynSetOption("AVL733",0,"parity","none")
asynSetOption("AVL733",0,"stop","1")
asynSetOption("AVL733",0,"clocal","Y")
asynSetOption("AVL733",0,"crtscts","N")

dbLoadRecords("db/avl733.db")

iocInit
