< envPaths

cd "${TOP}"

epicsEnvSet("STREAM_PROTOCOL_PATH","$(TOP)/protocols")

dbLoadDatabase "dbd/avl733.dbd"
avl733_registerRecordDeviceDriver pdbbase

drvAsynSerialPortConfigure("AVL733","/tmp/avl733-ioc",0,0,0)

asynSetOption("AVL733",-1,"baud","9600")
asynSetOption("AVL733",-1,"bits","8")
asynSetOption("AVL733",-1,"parity","none")
asynSetOption("AVL733",-1,"stop","1")
asynSetOption("AVL733",-1,"clocal","Y")
asynSetOption("AVL733",-1,"crtscts","N")

dbLoadRecords("db/avl733.db")

iocInit

asynSetTraceFile("AVL733",0,"/tmp/avl733_test_serial.log")
asynSetTraceMask("AVL733",0,"error+driver")
asynSetTraceIOMask("AVL733",0,"ascii+escape")
asynSetTraceInfoMask("AVL733",0,"time+port")
