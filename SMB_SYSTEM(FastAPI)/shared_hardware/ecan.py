# -*- coding: utf-8 -*-
import ctypes
from ctypes import *
import os
import logging
import numpy as np

# 导入依赖的状态模块
from service_can_storage import state as can_state
from service_valve_storage import state as valve_state

# --- CAN总线配置 ---
DevType = c_uint
USBCAN1 = DevType(3)
USBCAN2 = DevType(4)
USBCANFD = DevType(6)

DevIndex = c_uint(2)
DevIndex1 = c_uint(1)
DevIndex2 = c_uint(0)

Channel1 = c_uint(0)
Channel2 = c_uint(1)
Channel3 = c_uint(0)
Channel4 = c_uint(1)
Channel5 = c_uint(0)

STATUS_ERR = 0
STATUS_OK = 1

# --- 硬件接口类定义 (ECAN Tools) ---
class BoardInfo(Structure):
    _fields_ = [
        ("hw_Version", c_ushort), ("fw_Version", c_ushort),
        ("dr_Version", c_ushort), ("in_Version", c_ushort),
        ("irq_Num", c_ushort), ("can_Num", c_byte),
        ("str_Serial_Num", c_byte * 20), ("str_hw_Type", c_byte * 40),
        ("Reserved", c_byte * 4)
    ]

class CAN_OBJ(Structure):
    _fields_ = [
        ("ID", c_uint), ("TimeStamp", c_uint),
        ("TimeFlag", c_byte), ("SendType", c_byte),
        ("RemoteFlag", c_byte), ("ExternFlag", c_byte),
        ("DataLen", c_byte), ("data", c_ubyte * 8),
        ("Reserved", c_byte * 3)
    ]

class INIT_CONFIG(Structure):
    _fields_ = [
        ("acccode", c_uint32), ("accmask", c_uint32),
        ("reserved", c_uint32), ("filter", c_byte),
        ("timing0", c_byte), ("timing1", c_byte),
        ("mode", c_byte)
    ]

class ECAN:
    def __init__(self):
        try:
            # 路径相对于项目根目录
            dll_path = os.path.join(os.getcwd(), 'ECanVci64.dll')
            self.dll = cdll.LoadLibrary(dll_path)
            logging.info(f"ECanVci64.dll loaded successfully from {dll_path}.")
        except Exception as e:
            logging.error(f"ECanVci64.dll couldn't be loaded: {e}")
            self.dll = None

    def OpenDevice(self, DeviceType, DeviceIndex):
        if not self.dll: return STATUS_ERR
        return self.dll.OpenDevice(DeviceType, DeviceIndex, 0)

    def CloseDevice(self, DeviceType, DeviceIndex):
        if not self.dll: return STATUS_ERR
        return self.dll.CloseDevice(DeviceType, DeviceIndex, 0)

    def InitCan(self, DeviceType, DeviceIndex, CanInd, Initconfig):
        if not self.dll: return STATUS_ERR
        return self.dll.InitCAN(DeviceType, DeviceIndex, CanInd, byref(Initconfig))

    def StartCan(self, DeviceType, DeviceIndex, CanInd):
        if not self.dll: return STATUS_ERR
        return self.dll.StartCAN(DeviceType, DeviceIndex, CanInd)

    def Tramsmit(self, DeviceType, DeviceIndex, CanInd, mcanobj):
        if not self.dll: return STATUS_ERR
        return self.dll.Transmit(DeviceType, DeviceIndex, CanInd, byref(mcanobj), c_uint16(1))

# 全局ECAN实例
ecan = ECAN()

# --- 核心控制函数 ---
def getTiming(mbaud):
    baud_map = {
        "1M": (0, 0x14), "800k": (0, 0x16), "666k": (0x80, 0xb6),
        "500k": (0, 0x1c), "400k": (0x80, 0xfa), "250k": (0x01, 0x1c),
        "200k": (0x81, 0xfa), "125k": (0x03, 0x1c), "100k": (0x04, 0x1c),
        "80k": (0x83, 0xff), "50k": (0x09, 0x1c)
    }
    return baud_map.get(mbaud, (0x01, 0x1c))

def caninit():
    if can_state.musbcanopen:
        logging.warning("CAN devices already open.")
        return True

    if not ecan.dll:
        logging.error("DLL not loaded, cannot initialize CAN.")
        return False

    initconfig = INIT_CONFIG(acccode=0, accmask=0xFFFFFFFF, filter=0, mode=0)
    initconfig.timing0, initconfig.timing1 = getTiming("250k")

    devices = [
        (USBCAN2, DevIndex, [Channel1, Channel2]),
        (USBCAN2, DevIndex1, [Channel3, Channel4]),
        (USBCAN2, DevIndex2, [Channel5])
    ]

    for dev_type, dev_idx, channels in devices:
        if ecan.OpenDevice(dev_type, dev_idx) != STATUS_OK:
            logging.error(f"OpenDevice Failed for index {dev_idx.value}!")
            return False
        for ch in channels:
            if ecan.InitCan(dev_type, dev_idx, ch, initconfig) != STATUS_OK:
                logging.error(f"InitCan Failed for index {dev_idx.value}, channel {ch.value}!")
                ecan.CloseDevice(dev_type, dev_idx)
                return False
            if ecan.StartCan(dev_type, dev_idx, ch) != STATUS_OK:
                logging.error(f"StartCan Failed for index {dev_idx.value}, channel {ch.value}!")
                ecan.CloseDevice(dev_type, dev_idx)
                return False

    can_state.musbcanopen = True
    logging.info("CAN devices initialized successfully (5 channels).")
    return True

def canclose():
    if not can_state.musbcanopen:
        logging.warning("CAN devices already closed.")
        return True

    if ecan.dll:
        ecan.CloseDevice(USBCAN2, DevIndex)
        ecan.CloseDevice(USBCAN2, DevIndex1)
        ecan.CloseDevice(USBCAN2, DevIndex2)

    can_state.musbcanopen = False
    logging.info("CAN devices closed.")
    return True

def updatecan(Index, Channel, state):
    if can_state.musbcanopen and ecan.dll:
        canobj = CAN_OBJ(ID=0x00000101, DataLen=1, ExternFlag=0, RemoteFlag=0)
        canobj.data[0] = int(state)
        if ecan.Tramsmit(USBCAN2, Index, Channel, canobj) == STATUS_OK:
            return True
    return False

def getstate():
    valve_state.statecan = [0] * 5
    for i in range(5):
        for j in range(5):
            valve_state.statecan[i] += valve_state.statematrix[i][j] * pow(2, j)
    valve_state.statematrix = np.zeros((5, 5), dtype=int)

def turnvalve():
    if can_state.musbcanopen:
        getstate()
        updatecan(DevIndex, Channel1, valve_state.statecan[0])
        updatecan(DevIndex, Channel2, valve_state.statecan[1])
        updatecan(DevIndex1, Channel3, valve_state.statecan[2])
        updatecan(DevIndex1, Channel4, valve_state.statecan[3])
        updatecan(DevIndex2, Channel5, valve_state.statecan[4])
        valve_state.selected_btn.clear()
        logging.info(f"Valves turned with states: {valve_state.statecan}")
        return True
    logging.error("Cannot turn valves, CAN not open.")
    return False

def turn_on_all():
    if can_state.musbcanopen:
        for ch_info in [(DevIndex, Channel1), (DevIndex, Channel2), (DevIndex1, Channel3), (DevIndex1, Channel4)]:
            updatecan(ch_info[0], ch_info[1], 31)
        updatecan(DevIndex2, Channel5, 15)
        logging.info("All valves turned ON.")
        return True
    return False

def turn_off_all():
    if can_state.musbcanopen:
        for ch_info in [(DevIndex, Channel1), (DevIndex, Channel2), (DevIndex1, Channel3), (DevIndex1, Channel4),
                        (DevIndex2, Channel5)]:
            updatecan(ch_info[0], ch_info[1], 0)
        logging.info("All valves turned OFF.")
        return True
    return False