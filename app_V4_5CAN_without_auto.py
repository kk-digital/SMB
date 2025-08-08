# -*- coding: utf-8 -*-
"""
一个基于Flask和SocketIO的Web应用，用于手动控制多通道CAN阀门、多路蠕动泵以及传感器。
该程序通过Web界面提供对硬件的底层手动操作，移除了所有预设的自动化控制流程。

主要功能:
- 初始化和关闭CAN通信设备。
- 通过CAN总线独立控制5个通道上的多个电磁阀。
- 通过串口独立控制11个蠕动泵的启停、速度和方向。
- 通过串口监控pH、温度、电导率三合一传感器。
- 实时通过WebSocket将泵和传感器的状态推送到前端页面。
- 提供了一套RESTful API用于前端调用。
"""

# --------------------------------------------------------------------------- #
# 导入模块
# --------------------------------------------------------------------------- #
import ctypes
from ctypes import *
import os
import sys
import time
import json
import threading
import queue
import logging

# 第三方库
import serial
import numpy as np
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
from concurrent.futures import ThreadPoolExecutor

# 自定义模块
from maniv import *

# --------------------------------------------------------------------------- #
# 全局配置与常量
# --------------------------------------------------------------------------- #

# --- 日志配置 ---
logging.basicConfig(level=logging.INFO)

# --- Web框架配置 ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
socketio = SocketIO(app, cors_allowed_origins="*")

# --- CAN总线配置 ---
DevType = c_uint
USBCAN1 = DevType(3)
USBCAN2 = DevType(4)
USBCANFD = DevType(6)

# CAN设备索引
DevIndex = c_uint(2)  # USBCAN-2 (索引2)
DevIndex1 = c_uint(1)  # USBCAN-2 (索引1)
DevIndex2 = c_uint(0)  # USBCAN-2 (索引0)

# CAN通道定义
Channel1 = c_uint(0)  # 设备索引2的通道1
Channel2 = c_uint(1)  # 设备索引2的通道2
Channel3 = c_uint(0)  # 设备索引1的通道1
Channel4 = c_uint(1)  # 设备索引1的通道2
Channel5 = c_uint(0)  # 设备索引0的通道1

# ECAN状态常量
STATUS_ERR = 0
STATUS_OK = 1

# --- 状态变量 ---
musbcanopen = False  # CAN设备是否打开的标志
statecan = [0] * 5  # 存储5个CAN通道的目标状态值
statematrix = np.zeros((5, 5), dtype=int)  # 5x5矩阵，用于计算每个通道的状态值
selected_btn = set()  # 存储前端被选中的阀门按钮ID

# --- 阀门配置 ---
# 阀门名称列表 (共24个阀门)
namelist = [
    "OV_01_04", "OV_01_03", "CV_01_02", "IV_01_04", "IV_01_03",
    "OV_01_02", "OV_01_01", "CV_01_01", "IV_01_02", "IV_01_01",
    "IV_01_05", "IV_01_06", "CV_01_03", "OV_01_05", "OV_01_06",
    "IV_01_07", "IV_01_08", "CV_01_04", "OV_01_07", "OV_01_08",
    "sampleport01", "sampleport02", "sampleport03", "sampleport04"
]

# 物理接线映射表 (将namelist中的阀门映射到statematrix中的位置)
# 映射规则: realist[k] = i * 5 + j，其中k是namelist的索引，i是CAN通道号(0-4)，j是端口号(0-4)
realist = [
    5, 6, 7, 8, 9,  # 对应 namelist 索引 0-4
    0, 1, 2, 3, 4,  # 对应 namelist 索引 5-9
    14, 13, 12, 11, 10,  # 对应 namelist 索引 10-14
    19, 18, 17, 16, 15,  # 对应 namelist 索引 15-19
    20, 21, 22, 23  # 对应 namelist 索引 20-23 (sampleports)
]

# 多路阀串口配置
VALVE_SWITCH_PORT = 'COM12'
valve_ser = None

# --- 泵配置 ---
pump_controls = {
    'Pump1': {'serial': None, 'speed': 0, 'port': 'COM8'},
    'Pump2': {'serial': None, 'speed': 0, 'port': 'COM11'},
    'Pump3': {'serial': None, 'speed': 0, 'port': 'COM13'},
    'Pump4': {'serial': None, 'speed': 0, 'port': 'COM17'},
    'Pump5': {'serial': None, 'speed': 0, 'port': 'COM18'},
    'Pump6': {'serial': None, 'speed': 0, 'port': 'COM15'},
    'Pump7': {'serial': None, 'speed': 0, 'port': 'COM10'},
    'Pump8': {'serial': None, 'speed': 0, 'port': 'COM7'},
    'Pump9': {'serial': None, 'speed': 0, 'port': 'COM5'},
    'Pump10': {'serial': None, 'speed': 0, 'port': 'COM16'},
    'Pump11': {'serial': None, 'speed': 0, 'port': 'COM9'},
}

# 泵状态存储字典
pump_status = {name: {'running': False, 'direction': 'CW', 'speed': 0, 'online': False} for name in
               pump_controls.keys()}
is_status_querying = False
status_query_thread = None

# --- 传感器配置 ---
SENSOR_PORT = 'COM14'
sensor_baudrate = 9600
sensor_timeout = 1
sensor_ser = None

# 传感器数据存储
sensor_values = {"pH": 0.0, "temperature": 0.0, "EC": 0.0}
is_sensor_running = False
sensor_thread = None


# --------------------------------------------------------------------------- #
# 硬件接口类定义 (ECAN Tools)
# --------------------------------------------------------------------------- #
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
    """封装ECanVci64.dll的类"""
    def __init__(self):
        try:
            cwdx = os.getcwd()
            self.dll = cdll.LoadLibrary(os.path.join(cwdx, 'ECanVci64.dll'))
            logging.info("ECanVci64.dll loaded successfully.")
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


# --------------------------------------------------------------------------- #
# 核心控制函数
# --------------------------------------------------------------------------- #

# === CAN总线控制 ===
def getTiming(mbaud):
    """根据波特率字符串返回定时器参数"""
    baud_map = {
        "1M": (0, 0x14), "800k": (0, 0x16), "666k": (0x80, 0xb6),
        "500k": (0, 0x1c), "400k": (0x80, 0xfa), "250k": (0x01, 0x1c),
        "200k": (0x81, 0xfa), "125k": (0x03, 0x1c), "100k": (0x04, 0x1c),
        "80k": (0x83, 0xff), "50k": (0x09, 0x1c)
    }
    return baud_map.get(mbaud, (0x01, 0x1c))  # 默认250k


def caninit():
    """初始化并启动所有5个CAN通道"""
    global musbcanopen
    if musbcanopen:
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

    musbcanopen = True
    logging.info("CAN devices initialized successfully (5 channels).")
    return True


def canclose():
    """关闭所有CAN设备"""
    global musbcanopen
    if not musbcanopen:
        logging.warning("CAN devices already closed.")
        return True

    if ecan.dll:
        ecan.CloseDevice(USBCAN2, DevIndex)
        ecan.CloseDevice(USBCAN2, DevIndex1)
        ecan.CloseDevice(USBCAN2, DevIndex2)

    musbcanopen = False
    logging.info("CAN devices closed.")
    return True


def updatecan(Index, Channel, state):
    """向指定的CAN通道发送一个字节的状态数据"""
    if musbcanopen and ecan.dll:
        canobj = CAN_OBJ(ID=0x00000101, DataLen=1, ExternFlag=0, RemoteFlag=0)
        canobj.data[0] = int(state)
        if ecan.Tramsmit(USBCAN2, Index, Channel, canobj) == STATUS_OK:
            return True
    return False


# === 泵控制 ===
def init_serial_connections():
    """初始化所有泵的串口连接"""
    global valve_ser
    # 初始化泵串口
    for pump_name, config in pump_controls.items():
        try:
            config['serial'] = serial.Serial(config['port'], 115200, timeout=1)
            logging.info(f"Successfully connected {pump_name} to {config['port']}")
        except Exception as e:
            logging.error(f"Failed to connect {pump_name} to {config['port']}: {e}")
            config['serial'] = None
    # 初始化多路阀串口
    try:
        valve_ser = serial.Serial(VALVE_SWITCH_PORT, baudrate=9600, timeout=1)
        logging.info(f"Successfully connected valve switcher to {VALVE_SWITCH_PORT}")
    except Exception as e:
        logging.error(f"Failed to connect valve switcher: {e}")
        valve_ser = None


def set_pump_direction(pname, direction):
    """设置单个泵的旋转方向"""
    if pname in pump_controls and pump_controls[pname]['serial']:
        try:
            cmd = b'C\n' if direction == "1" else b'R\n'
            pump_controls[pname]['serial'].write(cmd)
        except Exception as e:
            logging.error(f"Error setting pump direction for {pname}: {e}")


def set_speed(pump_name, speed):
    """设置单个泵的转速"""
    if pump_name in pump_controls and pump_controls[pump_name]['serial']:
        try:
            speed = max(0, min(1023, int(speed)))
            pump_controls[pump_name]['serial'].write(b'S\n')
            command = f'V{speed}\n'.encode()
            pump_controls[pump_name]['serial'].write(command)
            pump_controls[pump_name]['speed'] = speed
        except Exception as e:
            logging.error(f"Error setting speed for {pump_name}: {e}")


def stop_pump(pump_name):
    """停止单个泵"""
    if pump_name in pump_controls and pump_controls[pump_name]['serial']:
        try:
            pump_controls[pump_name]['serial'].write(b'T\n')
        except Exception as e:
            logging.error(f"Failed to stop {pump_name}: {e}")


def stop_all_pumps():
    """停止所有泵"""
    for pump_name in pump_controls:
        stop_pump(pump_name)
    logging.info("All pumps stopped.")


# === 阀门控制 ===
def count(k):
    """
    根据前端点击的阀门ID(k)，更新状态矩阵。
    这是一个toggle操作，即将对应阀门状态在0和1之间切换。
    """
    global statematrix, selected_btn
    i = realist[k] // 5  # 计算通道号
    j = realist[k] % 5  # 计算端口号
    if statematrix[i][j] == 0:
        statematrix[i][j] = 1
        selected_btn.add(k)
    else:
        statematrix[i][j] = 0
        selected_btn.discard(k)


def getstate():
    """
    根据statematrix计算每个CAN通道的最终状态值。
    每个通道的状态是一个整数，其二进制位对应于该通道上每个阀门的开关状态。
    """
    global statecan, statematrix
    statecan = [0] * 5
    for i in range(5):  # 遍历5个通道
        for j in range(5):  # 遍历每个通道的5个端口
            statecan[i] += statematrix[i][j] * pow(2, j)
    statematrix = np.zeros((5, 5), dtype=int)  # 计算后重置矩阵


def turnvalve():
    """执行阀门操作，将计算好的状态值发送到对应的5个CAN通道"""
    if musbcanopen:
        getstate()
        updatecan(DevIndex, Channel1, statecan[0])
        updatecan(DevIndex, Channel2, statecan[1])
        updatecan(DevIndex1, Channel3, statecan[2])
        updatecan(DevIndex1, Channel4, statecan[3])
        updatecan(DevIndex2, Channel5, statecan[4])
        selected_btn.clear()
        logging.info(f"Valves turned with states: {statecan}")
        return True
    logging.error("Cannot turn valves, CAN not open.")
    return False


def turn_on_all():
    """打开所有CAN控制的阀门"""
    if musbcanopen:
        # 前4个通道，每个5个阀门，全开是 2^0+...+2^4 = 31
        for ch_info in [(DevIndex, Channel1), (DevIndex, Channel2), (DevIndex1, Channel3), (DevIndex1, Channel4)]:
            updatecan(ch_info[0], ch_info[1], 31)
        # 第5个通道，4个阀门，全开是 2^0+...+2^3 = 15
        updatecan(DevIndex2, Channel5, 15)
        logging.info("All valves turned ON.")
        return True
    return False


def turn_off_all():
    """关闭所有CAN控制的阀门"""
    if musbcanopen:
        for ch_info in [(DevIndex, Channel1), (DevIndex, Channel2), (DevIndex1, Channel3), (DevIndex1, Channel4),
                        (DevIndex2, Channel5)]:
            updatecan(ch_info[0], ch_info[1], 0)
        logging.info("All valves turned OFF.")
        return True
    return False


def valveswitch(target_pole):
    """控制多路切换阀 (通过独立串口)"""
    mani = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "0A"]  # 假设的命令
    if valve_ser:
        # getcommand需要根据实际协议在maniv.py中实现
        send_hex_frame(valve_ser, getcommand(mani[target_pole - 1]))
        logging.info(f"Switched valve to pole {target_pole}")


def injct_pump_input():
    """注射泵吸液 (示例，打开sampleport03)"""
    if musbcanopen:
        # 控制CAN301通道，打开第3个阀门 (值为 2^2 = 4)
        updatecan(DevIndex2, Channel5, 4)
        if pump_controls["Pump5"]['serial']:
            pump_controls["Pump5"]['serial'].write(b'R\n')  # 反转
            pump_controls["Pump5"]['serial'].write(b'A\n')  # 启动
        logging.info("Inject pump input sequence initiated.")


def injct_pump_output():
    """注射泵排液 (示例，打开sampleport04)"""
    if musbcanopen:
        # 控制CAN301通道，打开第4个阀门 (值为 2^3 = 8)
        updatecan(DevIndex2, Channel5, 8)
        if pump_controls["Pump5"]['serial']:
            pump_controls["Pump5"]['serial'].write(b'C\n')  # 正转
            pump_controls["Pump5"]['serial'].write(b'A\n')  # 启动
        logging.info("Inject pump output sequence initiated.")


def stop_system():
    """停止所有泵和阀门"""
    stop_all_pumps()
    turn_off_all()
    logging.info("System fully stopped.")


# === 传感器控制 ===
def open_sensor_serial():
    """打开传感器串口"""
    global sensor_ser
    try:
        if sensor_ser and sensor_ser.is_open:
            sensor_ser.close()
        sensor_ser = serial.Serial(SENSOR_PORT, sensor_baudrate, timeout=sensor_timeout)
        logging.info(f"Sensor serial port {SENSOR_PORT} opened.")
        return True
    except serial.SerialException as e:
        logging.error(f"Failed to open sensor serial port: {e}")
        return False


def close_sensor_serial():
    """关闭传感器串口"""
    global sensor_ser
    if sensor_ser and sensor_ser.is_open:
        sensor_ser.close()
        sensor_ser = None
        logging.info("Sensor serial port closed.")


def send_sensor_hex_frame(hex_string):
    """向传感器发送十六进制命令"""
    if sensor_ser and sensor_ser.is_open:
        try:
            byte_data = bytes.fromhex(hex_string.replace(" ", ""))
            sensor_ser.write(byte_data)
            return True
        except Exception as e:
            logging.error(f"Error sending sensor command: {e}")
    return False


def receive_sensor_data():
    """从传感器接收数据"""
    if sensor_ser and sensor_ser.is_open and sensor_ser.in_waiting > 0:
        try:
            data = sensor_ser.read(sensor_ser.in_waiting)
            return data.hex().upper()
        except Exception as e:
            logging.error(f"Error receiving sensor data: {e}")
    return None


# --------------------------------------------------------------------------- #
# 后台监控任务
# --------------------------------------------------------------------------- #
def query_sensor_data():
    """
    在后台线程中循环查询传感器数据。
    """
    global sensor_values, is_sensor_running
    while is_sensor_running:
        try:
            # Modbus命令: 查询5个寄存器 (pH, temp, EC)
            command = "01 03 00 00 00 05 85 C9"
            if send_sensor_hex_frame(command):
                time.sleep(0.2)  # 等待响应
                response = receive_sensor_data()
                if response and len(
                        response) >= 20:  # 1*2 (addr) + 1*2 (func) + 1*2 (len) + 5*2 (data) * 2 + 2*2 (crc) = 20
                    sensor_values["pH"] = int(response[6:10], 16) / 100.0
                    sensor_values["temperature"] = int(response[10:14], 16) / 10.0
                    sensor_values["EC"] = int(response[14:18], 16)
                    socketio.emit('sensor_data', sensor_values)  # 通过WebSocket发送
        except Exception as e:
            logging.error(f"Sensor query loop error: {e}")
        finally:
            time.sleep(1)  # 每隔1秒查询一次


def start_sensor_monitoring():
    """启动传感器监控线程"""
    global is_sensor_running, sensor_thread
    if not is_sensor_running:
        if open_sensor_serial():
            is_sensor_running = True
            sensor_thread = threading.Thread(target=query_sensor_data, daemon=True)
            sensor_thread.start()
            logging.info("Sensor monitoring started.")
            return True
    return False


def stop_sensor_monitoring():
    """停止传感器监控线程"""
    global is_sensor_running
    if is_sensor_running:
        is_sensor_running = False
        if sensor_thread and sensor_thread.is_alive():
            sensor_thread.join(timeout=2)
        close_sensor_serial()
        logging.info("Sensor monitoring stopped.")


def query_pump_status_optimized(pump_name):
    """查询单个泵的状态"""
    ser = pump_controls[pump_name].get('serial')
    if not (ser and ser.isOpen()):
        pump_status[pump_name]['online'] = False
        return

    try:
        ser.reset_input_buffer()
        ser.write(b'Q\n')
        response = ser.read_until(b'\n', timeout=0.05).decode('utf-8', errors='ignore')

        if response and "STATUS:" in response:
            status_data = json.loads(response.split("STATUS:")[1])
            pump_status[pump_name].update({
                'running': status_data.get('running', False),
                'direction': status_data.get('direction', 'CW'),
                'speed': status_data.get('speed', 0),
                'online': True
            })
        else:
            pump_status[pump_name]['online'] = False
    except (serial.SerialException, json.JSONDecodeError, KeyError) as e:
        # logging.warning(f"Querying {pump_name} status failed: {e}")
        pump_status[pump_name]['online'] = False


def query_all_pumps_status_parallel():
    """使用线程池并行查询所有泵的状态"""
    global is_status_querying
    with ThreadPoolExecutor(max_workers=len(pump_controls)) as executor:
        while is_status_querying:
            try:
                list(executor.map(query_pump_status_optimized, pump_controls.keys()))
                socketio.emit('pump_status', pump_status)  # 发送聚合后的状态
                time.sleep(0.2)  # 控制查询频率
            except Exception as e:
                logging.error(f"Pump query loop error: {e}")
                time.sleep(0.5)


def start_pump_status_monitoring():
    """启动泵状态监控线程"""
    global is_status_querying, status_query_thread
    if not is_status_querying:
        is_status_querying = True
        status_query_thread = threading.Thread(target=query_all_pumps_status_parallel, daemon=True)
        status_query_thread.start()
        logging.info("Pump status monitoring started.")
        return True
    return False


def stop_pump_status_monitoring():
    """停止泵状态监控线程"""
    global is_status_querying
    if is_status_querying:
        is_status_querying = False
        if status_query_thread and status_query_thread.is_alive():
            status_query_thread.join(timeout=1)
        logging.info("Pump status monitoring stopped.")


# --------------------------------------------------------------------------- #
# Web服务与API接口
# --------------------------------------------------------------------------- #
@app.route('/')
def index():
    """渲染主页面"""
    return render_template('html_V5_without_auto.html')  # 确保HTML文件名正确


# --- 系统与状态API ---
@app.route('/api/init_can', methods=['POST'])
def api_init_can():
    success = caninit()
    return jsonify({'success': success, 'can_open': musbcanopen})


@app.route('/api/close_can', methods=['POST'])
def api_close_can():
    success = canclose()
    return jsonify({'success': success, 'can_open': musbcanopen})


@app.route('/api/system/stop', methods=['POST'])
def api_system_stop():
    stop_system()
    return jsonify({'success': True})


@app.route('/api/status', methods=['GET'])
def api_get_status():
    """获取系统当前所有状态的快照"""
    return jsonify({
        'can_open': musbcanopen,
        'sensor_running': is_sensor_running,
        'pump_monitor_running': is_status_querying,
        'sensor_values': sensor_values,
        'pump_status': pump_status,
        'selected_valves': list(selected_btn)
    })


# --- 泵控制API ---
@app.route('/api/pump/set_speed', methods=['POST'])
def api_set_pump_speed():
    data = request.get_json()
    set_speed(data.get('pump_name'), data.get('speed'))
    return jsonify({'success': True})


@app.route('/api/pump/set_direction', methods=['POST'])
def api_set_pump_direction():
    data = request.get_json()
    set_pump_direction(data.get('pump_name'), data.get('direction'))
    return jsonify({'success': True})


@app.route('/api/pump/stop_all', methods=['POST'])
def api_stop_all_pumps():
    stop_all_pumps()
    return jsonify({'success': True})


@app.route('/api/pump/stop', methods=['POST'])
def api_stop_pump():
    data = request.get_json()
    stop_pump(data.get('pump_name'))
    return jsonify({'success': True})


@app.route('/api/pump_monitor/start', methods=['POST'])
def api_start_pump_monitor():
    success = start_pump_status_monitoring()
    return jsonify({'success': success})


@app.route('/api/pump_monitor/stop', methods=['POST'])
def api_stop_pump_monitor():
    stop_pump_status_monitoring()
    return jsonify({'success': True})


# --- 阀门控制API ---
@app.route('/api/valve/toggle', methods=['POST'])
def api_toggle_valve():
    data = request.get_json()
    count(data.get('valve_id'))
    return jsonify({'success': True, 'selected': list(selected_btn)})


@app.route('/api/valve/turn', methods=['POST'])
def api_turn_valve():
    success = turnvalve()
    return jsonify({'success': success})


@app.route('/api/valve/turn_on_all', methods=['POST'])
def api_turn_on_all():
    success = turn_on_all()
    return jsonify({'success': success})


@app.route('/api/valve/turn_off_all', methods=['POST'])
def api_turn_off_all():
    success = turn_off_all()
    return jsonify({'success': success})


@app.route('/api/valve/switch', methods=['POST'])
def api_valve_switch():
    data = request.get_json()
    valveswitch(data.get('target_pole'))
    return jsonify({'success': True})


@app.route('/api/inject_pump/input', methods=['POST'])
def api_inject_pump_input():
    injct_pump_input()
    return jsonify({'success': True})


@app.route('/api/inject_pump/output', methods=['POST'])
def api_inject_pump_output():
    injct_pump_output()
    return jsonify({'success': True})


# --- 传感器API ---
@app.route('/api/sensor/start', methods=['POST'])
def api_start_sensor():
    success = start_sensor_monitoring()
    return jsonify({'success': success})


@app.route('/api/sensor/stop', methods=['POST'])
def api_stop_sensor():
    stop_sensor_monitoring()
    return jsonify({'success': True})


# --- WebSocket事件处理 ---
@socketio.on('connect')
def handle_connect():
    logging.info('Client connected')
    # 连接建立时，立即发送一次当前状态
    emit('status_update', {
        'can_open': musbcanopen,
        'sensor_running': is_sensor_running,
        'pump_monitor_running': is_status_querying
    })


@socketio.on('disconnect')
def handle_disconnect():
    logging.info('Client disconnected')


# --------------------------------------------------------------------------- #
# 主程序入口
# --------------------------------------------------------------------------- #
if __name__ == '__main__':
    def cleanup():
        """在程序退出前执行资源清理"""
        logging.info("Cleaning up resources...")
        stop_sensor_monitoring()
        stop_pump_status_monitoring()
        stop_all_pumps()
        if musbcanopen:
            turn_off_all()  # 关闭所有阀门
            canclose()

        for pump_name, config in pump_controls.items():
            if config['serial'] and config['serial'].is_open:
                config['serial'].close()
        if valve_ser and valve_ser.is_open:
            valve_ser.close()
        logging.info("Cleanup finished.")


    try:
        logging.info("Starting Web server...")
        # 初始化所有串口连接
        init_serial_connections()
        # 启动Web服务器
        # allow_unsafe_werkzeug=True 是为了兼容新版Flask的开发服务器
        socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)

    except Exception as e:
        logging.critical(f"An error occurred during startup: {e}")
    finally:
        cleanup()