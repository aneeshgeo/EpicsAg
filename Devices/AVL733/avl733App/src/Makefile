# SPDX-FileCopyrightText: 2003 Argonne National Laboratory
#
# SPDX-License-Identifier: EPICS

TOP=../..

include $(TOP)/configure/CONFIG
#----------------------------------------
#  ADD MACRO DEFINITIONS AFTER THIS LINE
#=============================

#=============================
# Build the IOC application

PROD_IOC = avl733
# avl733.dbd will be created and installed
DBD += avl733.dbd

# avl733.dbd will be made up from these files:
avl733_DBD += base.dbd
avl733_DBD += asyn.dbd
avl733_DBD += drvAsynSerialPort.dbd
avl733_DBD += stream.dbd

# Include dbd files from all support applications:
#avl733_DBD += xxx.dbd

# Add all the support libraries needed by this IOC
#avl733_LIBS += xxx

# avl733_registerRecordDeviceDriver.cpp derives from avl733.dbd
avl733_SRCS += avl733_registerRecordDeviceDriver.cpp

# Build the main IOC entry point on workstation OSs.
avl733_SRCS_DEFAULT += avl733Main.cpp
avl733_SRCS_vxWorks += -nil-

# Add support from base/src/vxWorks if needed
#avl733_OBJS_vxWorks += $(EPICS_BASE_BIN)/vxComLibrary

# Link ASYN and StreamDevice
avl733_LIBS += stream
avl733_LIBS += asyn

# Finally link to the EPICS Base libraries
avl733_LIBS += $(EPICS_BASE_IOC_LIBS)

#===========================

include $(TOP)/configure/RULES
#----------------------------------------
#  ADD RULES AFTER THIS LINE
