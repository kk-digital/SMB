# -*- coding: utf-8 -*-
import numpy as np
import serial

# --- 阀门配置 (保持原样) ---
namelist = [
    "OV_01_04", "OV_01_03", "CV_01_02", "IV_01_04", "IV_01_03",
    "OV_01_02", "OV_01_01", "CV_01_01", "IV_01_02", "IV_01_01",
    "IV_01_05", "IV_01_06", "CV_01_03", "OV_01_05", "OV_01_06",
    "IV_01_07", "IV_01_08", "CV_01_04", "OV_01_07", "OV_01_08",
    "sampleport01", "sampleport02", "sampleport03", "sampleport04"
]

realist = [
    5, 6, 7, 8, 9, 0, 1, 2, 3, 4, 14, 13, 12, 11, 10,
    19, 18, 17, 16, 15, 20, 21, 22, 23
]

VALVE_SWITCH_PORT = 'COM12'

# --- 状态变量 ---
statecan = [0] * 5
statematrix = np.zeros((5, 5), dtype=int)
selected_btn = set()
valve_ser: serial.Serial = None