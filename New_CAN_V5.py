# --*--utf8--*--
import ctypes
import tkinter.ttk
from ctypes import *
from tkinter import *
# from tkinter.tix import *
from tkinter import ttk
from tkinter.messagebox import *
import os,sys
# import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
import serial
import numpy as np
from maniv import *

import json
from concurrent.futures import ThreadPoolExecutor
import queue

import threading



# Define the data type for device type as a 32-bit unsigned integer
DevType = c_uint

# List of available serial port connections for devices
#serial_ports = ['COM4', 'COM5', 'COM6', 'COM46', 'COM10', 'COM11', 'COM25', 'COM45', 'COM44', 'COM7', 'COM8', 'COM9']

# Standard baud rate for serial communication (data transmission speed)
baud_rate = 9600
'''
    Device Type
'''
# Define constants for different types of CAN devices using the device type variable
USBCAN1 = DevType(3)  # Device type 3 represents USBCAN1
USBCAN2 = DevType(4)  # Device type 4 represents USBCAN2
USBCANFD = DevType(6)  # Device type 6 represents USBCANFD
'''
    Device Index
'''
# Define the index of the CAN device as a 32-bit unsigned integer
DevIndex = c_uint(2)  # Device index 0 for the first device
DevIndex1 = c_uint(1)  # Device index 1 for the second device
DevIndex2 = c_uint(0)  # Device index 1 for the second device
'''
    Channel
'''
# Define channels for CAN communication as 32-bit unsigned integers
Channel1 = c_uint(0)  # Channel 0 for CAN1
Channel2 = c_uint(1)  # Channel 1 for CAN2
Channel3 = c_uint(0)  # Channel 0 for CAN3 (similar to CAN1)
Channel4 = c_uint(1)  # Channel 1 for CAN4 (similar to CAN2)
Channel5 = c_uint(0)  # Channel 0 for CAN3 (similar to CAN1)
Channel6 = c_uint(1)
'''
    ECAN Status
'''
# Define status constants for ECAN (CAN bus status)
STATUS_ERR = 0  # Indicates an error status
STATUS_OK = 1  # Indicates a successful/ok status

statecan=[0]*6
statematrix=np.zeros((6,4),dtype=int)
'''
    Device Information
'''
running1 = False
running2 = False
running3 = False
running4 = False
running5 = False
running6 = False
running01 = False
running02 = False
running03 = False
running04 = False
X = 50





# 传感器串口配置
SENSOR_PORT = 'COM14'  # 传感器串口
sensor_baudrate = 9600
sensor_timeout = 1

# 传感器数据存储
sensor_values = {
    "pH": 0.0,
    "temperature": 0.0,
    "EC": 0.0
}

# 传感器查询控制
is_sensor_running = False
sensor_thread = None
sensor_ser = None




# Device Information
# A dictionary to store information and control objects for multiple pumps
pump_controls = {
    'Pump1': {'serial': serial.Serial('COM8', 115200, timeout=1), 'speed': 0},
    'Pump2': {'serial': serial.Serial('COM11', 115200, timeout=1), 'speed': 0},
    'Pump3': {'serial': serial.Serial('COM13', 115200, timeout=1), 'speed': 0},
    'Pump4': {'serial': serial.Serial('COM17', 115200, timeout=1), 'speed': 0},
    'Pump5': {'serial': serial.Serial('COM18', 115200, timeout=1), 'speed': 0},
    'Pump6': {'serial': serial.Serial('COM15', 115200, timeout=1), 'speed': 0},
    'Pump7': {'serial': serial.Serial('COM10', 115200, timeout=1), 'speed': 0},
    'Pump8': {'serial': serial.Serial('COM7', 115200, timeout=1), 'speed': 0},
    'Pump9': {'serial': serial.Serial('COM5', 115200, timeout=1), 'speed': 0},
    'Pump10': {'serial': serial.Serial('COM16', 115200, timeout=1), 'speed': 0},
    'Pump11': {'serial': serial.Serial('COM19', 115200, timeout=1), 'speed': 0},
}

# 在 pump_controls 字典定义后添加泵状态存储字典
pump_status = {}
for pump_name in pump_controls.keys():
    pump_status[pump_name] = {
        'running': False,
        'direction': 'CW',
        'speed': 0,
        'delay': 0,
        'steps': 0,
        'online': False  # 是否在线
    }

# 状态查询控制
is_status_querying = False
status_query_thread = None


buttons=[]
selected_btn=set()
realist=[14,18,22,2,6,15,19,23,3,7,5,1,21,17,13,4,0,20,16,12,8,9,10,11]
namelist=["OV_01_04","OV_01_03","CV_01_02","IV_01_04","IV_01_03","OV_01_02","OV_01_01","CV_01_01","IV_01_02","IV_01_01",
          "IV_01_05","IV_01_06","CV_01_03","OV_01_05","OV_01_06","IV_01_07","IV_01_08","CV_01_04","OV_01_07","OV_01_08",
          "sampleport01","sampleport02","sampleport03","sampleport04"]

pumpnamelist=["OP_01_01","IP_01_01","OP_DI","CP_01_01",
              "inject_pump","CP_01_02","IP_01_02","OP_01_02",
              "IP_DI","CP_01_03","CP_01_04"]
mani=["01","02","03","04","05","06","07","08","09","0A"]
SERIAL_PORT1 = 'COM12'  # Windows 示例
ECPH_PORT1 = 'COM14'

# 打开串行端口
valve_ser = serial.Serial(SERIAL_PORT1, baudrate=9600, timeout=1)
# PHEC_ser=serial.Serial(ECPH_PORT1, baudrate=9600, timeout=1)
PHEC_ser = None  # 避免与传感器串口冲突
# = serial.Serial(SERIAL_PORT2, baudrate=115200, timeout=timeout)


class BoardInfo(Structure):
    # Define the fields of the BoardInfo structure
    _fields_ = [
        ("hw_Version", c_ushort),  # Hardware version number, represented in hexadecimal
        ("fw_Version", c_ushort),  # Firmware version number, represented in hexadecimal
        ("dr_Version", c_ushort),  # Driver version number, represented in hexadecimal
        ("in_Version", c_ushort),  # Interface library version number, represented in hexadecimal
        ("irq_Num", c_ushort),  # Interrupt number used by the board
        ("can_Num", c_byte),  # Indicates the number of CAN channels available on the board
        ("str_Serial_Num", c_byte * 20),  # Serial number of the board, represented in ASCII
        ("str_hw_Type", c_byte * 40),  # Hardware type, represented in ASCII
        ("Reserved", c_byte * 4)  # Reserved bytes for system use
    ]

# Define a structure for a CAN message frame (CAN_OBJ)
class CAN_OBJ(Structure):
    _fields_ = [
        ("ID", c_uint),  # Frame ID of the CAN message
        ("TimeStamp", c_uint),  # Timestamp when the message frame is received, in microseconds, starting from CAN controller initialization
        ("TimeFlag", c_byte),  # Indicates if the TimeStamp is used; when set to 1, the TimeStamp is valid. TimeFlag and TimeStamp are meaningful only for received frames.
        ("SendType", c_byte),
        # Specifies the type of transmission:
        # =0: Normal transmission
        # =1: Single-shot transmission (no automatic retransmission)
        # =2: Self-send and self-receive (for testing if the CAN card is damaged)
        # =3: Single-shot self-send and self-receive (transmits only once, for self-testing)
        # This field is meaningful only for transmitted frames.
        ("RemoteFlag", c_byte),  # Indicates if the frame is a remote frame. =0 for a data frame, =1 for a remote frame.
        ("ExternFlag", c_byte),  # Indicates if the frame is an extended frame. =0 for a standard frame (11-bit ID), =1 for an extended frame (29-bit ID).
        ("DataLen", c_byte),  # Data length (DLC, Data Length Code) of the CAN frame (<=8), indicating the length of the data.
        ("data", c_ubyte * 8),  # Data field of the CAN message, constrained by the DataLen value.
        ("Reserved", c_byte * 3)  # Reserved bytes for system use.
    ]


# Define a structure for initializing the CAN configuration (INIT_CONFIG)
class INIT_CONFIG(Structure):
    _fields_ = [
        ("acccode", c_uint32),  # Acceptance code for frame filtering, used by the SJA1000 controller.
        ("accmask", c_uint32),  # Mask code for frame filtering, used by the SJA1000 controller. It is recommended to set it to 0xFFFF FFFF, meaning all frames are received.
        ("reserved", c_uint32),  # Reserved for system use.
        ("filter", c_byte),  # Filter enable flag. =0: Disabled, =1: Enabled. If enabled, refer to the SJA1000 acceptance filter settings for the acceptance code and mask.
        ("timing0", c_byte),  # Baud rate timer 0. Refer to page 7 of the dynamic library manual for details.
        ("timing1", c_byte),  # Baud rate timer 1. Refer to page 7 of the dynamic library manual for details.
        ("mode", c_byte)  # Operating mode. =0: Normal mode, =1: Listen-only mode, =2: Self-send and self-receive mode.
    ]


cwdx = os.getcwd()

# This class, `ECAN`, provides a wrapper around the ECAN device's DLL library functions,
# enabling interaction with the CAN device for various operations such as opening/closing
# the device, initializing and starting communication, reading board information,
# receiving messages, and transmitting messages. It uses `ctypes` to interact with
# the DLL functions, passing parameters like device type, index, and CAN configurations.
# Error handling is included for each method to catch and raise exceptions, ensuring that
# issues during communication are logged and can be further handled by the caller.
class ECAN(object):
    def __init__(self):
        self.dll = cdll.LoadLibrary(cwdx + '/ECanVci64.dll')
        if self.dll == None:
            print("DLL Couldn't be loaded")

    def OpenDevice(self, DeviceType, DeviceIndex):
        try:
            return self.dll.OpenDevice(DeviceType, DeviceIndex, 0)
        except:
            print("Exception on OpenDevice!")
            raise

    def CloseDevice(self, DeviceType, DeviceIndex):
        try:
            return self.dll.CloseDevice(DeviceType, DeviceIndex, 0)
        except:
            print("Exception on CloseDevice!")
            raise

    def InitCan(self, DeviceType, DeviceIndex, CanInd, Initconfig):
        try:
            return self.dll.InitCAN(DeviceType, DeviceIndex, CanInd, byref(Initconfig))
        except:
            print("Exception on InitCan!")
            raise

    def StartCan(self, DeviceType, DeviceIndex, CanInd):
        try:
            return self.dll.StartCAN(DeviceType, DeviceIndex, CanInd)
        except:
            print("Exception on StartCan!")
            raise

    def ReadBoardInfo(self, DeviceType, DeviceIndex):
        try:
            mboardinfo = BoardInfo()
            ret = self.dll.ReadBoardInfo(DeviceType, DeviceIndex, byref(mboardinfo))
            return mboardinfo, ret
        except:
            print("Exception on ReadBoardInfo!")
            raise

    def Receivce(self, DeviceType, DeviceIndex, CanInd, length):
        try:
            recmess = (CAN_OBJ * length)()
            ret = self.dll.Receive(DeviceType, DeviceIndex, CanInd, byref(recmess), length, 0)
            return length, recmess, ret
        except:
            print("Exception on Receive!")
            raise

    def Tramsmit(self, DeviceType, DeviceIndex, CanInd, mcanobj):
        try:
            # mCAN_OBJ=CAN_OBJ*2
            # self.dll.Transmit.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, POINTER(CAN_OBJ),
            # ctypes.c_uint16]
            return self.dll.Transmit(DeviceType, DeviceIndex, CanInd, byref(mcanobj), c_uint16(1))
        except:
            print("Exception on Tramsmit!")
            raise


# ================== 修改:添加泵状态查询函数 ==================


def query_pump_status_optimized(pump_name):
    """优化的单个泵状态查询函数"""
    global pump_status
    if pump_name in pump_controls:
        try:
            ser = pump_controls[pump_name]['serial']
            if ser.isOpen():
                # 清空缓冲区，避免读取到旧数据
                ser.reset_input_buffer()

                # 发送查询命令
                ser.write(b'Q\n')

                # 使用更短的超时时间，更快响应
                start_time = time.time()
                response = ""

                # 非阻塞读取，超时时间缩短到50ms
                while time.time() - start_time < 0.05:  # 50ms超时
                    if ser.in_waiting > 0:
                        try:
                            data = ser.read(ser.in_waiting).decode('utf-8')
                            response += data
                            if '\n' in response:  # 找到完整响应
                                break
                        except:
                            break
                    time.sleep(0.001)  # 1ms检查间隔

                # 解析响应
                if response.strip():
                    lines = response.strip().split('\n')
                    for line in lines:
                        if line.startswith("STATUS:"):
                            try:
                                status_json = line[7:]  # 去掉"STATUS:"前缀
                                status_data = json.loads(status_json)

                                # 更新状态
                                pump_status[pump_name].update({
                                    'running': status_data.get('running', False),
                                    'direction': status_data.get('direction', 'CW'),
                                    'speed': status_data.get('speed', 0),
                                    'delay': status_data.get('delay', 0),
                                    'steps': status_data.get('steps', 0),
                                    'online': True,
                                    'last_update': time.time()
                                })
                                return True
                            except json.JSONDecodeError as e:
                                print(f"JSON解析错误 {pump_name}: {e}")
                                pump_status[pump_name]['online'] = False
                                return False

                # 如果没有收到有效响应
                pump_status[pump_name]['online'] = False
                return False
            else:
                pump_status[pump_name]['online'] = False
                return False
        except Exception as e:
            print(f"查询{pump_name}状态错误: {e}")
            pump_status[pump_name]['online'] = False
            return False
    return False


def query_all_pumps_status_parallel():
    """并行查询所有泵的状态"""
    global is_status_querying

    # 创建线程池，最多同时查询4个泵
    with ThreadPoolExecutor(max_workers=4) as executor:
        while is_status_querying:
            try:
                start_time = time.time()

                # 提交所有查询任务
                future_to_pump = {
                    executor.submit(query_pump_status_optimized, pump_name): pump_name
                    for pump_name in pump_controls.keys()
                }

                # 等待所有任务完成，设置较短的超时
                for future in future_to_pump:
                    try:
                        future.result(timeout=0.1)  # 100ms超时
                    except Exception as e:
                        pump_name = future_to_pump[future]
                        print(f"查询{pump_name}超时: {e}")

                # 更新GUI显示
                if is_status_querying:
                    # 使用队列异步更新GUI，避免阻塞
                    try:
                        root.after_idle(update_pump_status_display_optimized)
                    except:
                        pass

                # 计算查询耗时，动态调整查询频率
                query_time = time.time() - start_time

                # 如果查询很快，可以更频繁地查询
                if query_time < 0.1:
                    sleep_time = 0.05  # 50ms
                elif query_time < 0.2:
                    sleep_time = 0.1  # 100ms
                else:
                    sleep_time = 0.2  # 200ms

                time.sleep(sleep_time)

            except Exception as e:
                print(f"查询循环错误: {e}")
                time.sleep(0.1)


def get_pump_status_cached(pump_name, max_age=0.5):
    """获取缓存的泵状态，避免频繁查询"""
    if pump_name in pump_status:
        status = pump_status[pump_name]
        last_update = status.get('last_update', 0)
        if time.time() - last_update < max_age:
            return status
    return None


def start_pump_status_monitoring_optimized():
    """优化的启动泵状态监控"""
    global is_status_querying, status_query_thread

    if not is_status_querying:
        is_status_querying = True

        # 使用并行查询
        status_query_thread = threading.Thread(target=query_all_pumps_status_parallel, daemon=True)
        status_query_thread.start()

        # 更新按钮状态
        btn_start_pump_monitor.config(state='disabled')
        btn_stop_pump_monitor.config(state='normal')
        pump_monitor_status_label.config(text="泵状态监控已启动", fg="green")
        print("优化版泵状态监控已启动")


def stop_pump_status_monitoring_optimized():
    """优化的停止泵状态监控"""
    global is_status_querying, status_query_thread

    is_status_querying = False

    if status_query_thread and status_query_thread.is_alive():
        status_query_thread.join(timeout=1)  # 缩短等待时间

    # 更新按钮状态
    btn_start_pump_monitor.config(state='normal')
    btn_stop_pump_monitor.config(state='disabled')
    pump_monitor_status_label.config(text="泵状态监控已停止", fg="gray")
    print("优化版泵状态监控已停止")



def update_pump_status_display_optimized():
    """优化的泵状态显示更新函数"""
    try:
        current_time = time.time()
        for i, pump_name in enumerate(pump_controls.keys()):
            if i < len(pump_status_labels):
                status = pump_status[pump_name]

                # 检查数据新鲜度（超过1秒认为离线）
                last_update = status.get('last_update', 0)
                is_fresh = (current_time - last_update) < 1.0

                if status['online'] and is_fresh:
                    status_text = f"{pumpnamelist[i]}: {'RUN' if status['running'] else 'STOP'} | {status['direction']} | {status['speed']}"
                    color = "green" if status['running'] else "gray"
                else:
                    status_text = f"{pumpnamelist[i]}: OFFLINE"
                    color = "red"

                # 只有状态变化时才更新标签，减少GUI刷新
                if pump_status_labels[i].cget('text') != status_text:
                    pump_status_labels[i].config(text=status_text, fg=color)

    except Exception as e:
        print(f"更新GUI显示错误: {e}")


def start_pump_status_monitoring():
    """启动泵状态监控"""
    global is_status_querying, status_query_thread

    if not is_status_querying:
        is_status_querying = True
        status_query_thread = threading.Thread(target=query_all_pumps_status_parallel, daemon=True)
        status_query_thread.start()

        # 更新按钮状态
        btn_start_pump_monitor.config(state='disabled')
        btn_stop_pump_monitor.config(state='normal')
        pump_monitor_status_label.config(text="泵状态监控已启动", fg="green")
        print("泵状态监控已启动")


def stop_pump_status_monitoring():
    """停止泵状态监控"""
    global is_status_querying, status_query_thread

    is_status_querying = False

    if status_query_thread and status_query_thread.is_alive():
        status_query_thread.join(timeout=2)

    # 更新按钮状态
    btn_start_pump_monitor.config(state='normal')
    btn_stop_pump_monitor.config(state='disabled')
    pump_monitor_status_label.config(text="泵状态监控已停止", fg="gray")
    print("泵状态监控已停止")


# The `set_speeds` function sets the speed of each pump based on user input.
# It iterates over each pump, retrieves the speed input from corresponding UI entry fields,
# and checks if the speed is within the valid range (0 to 255).
# If the input is valid, it updates the speed in the `pump_controls` dictionary
# and sends the speed value via serial communication to the corresponding pump.
# If the serial connection is open, the speed is written as a command to the device.
# In case of invalid input (e.g., non-numeric values), it displays an error message.
def set_pump_direction(pname, tt):
    if pname in pump_controls:
        try:
            if tt == "1":
                pump_controls[pname]['serial'].write(b'C\n')
            # 发送设置速度的命令 (例如 'Vxxx\n')
            else:
                pump_controls[pname]['serial'].write(b'R\n')
        except Exception as e:
            print(f"Error")
    else:
        print(f"Pump {pname} not found.")

def turn_on_pump(pname,speed,tt):
    set_pump_direction(pname,tt)
    time.sleep(0.05)
    set_speed(pname,speed)
def set_speed(pump_name, speed):
    # 检查泵是否存在于泵控制字典中
    if pump_name in pump_controls:
        try:
            # 确保速度在0到1023的范围内
            speed = max(0, min(1023, speed))

            # 向泵发送启动命令 (假设 'S\n' 是启动泵的命令)
            pump_controls[pump_name]['serial'].write(b'S\n')
            # 发送设置速度的命令 (例如 'Vxxx\n')
            command = f'V{speed}\n'.encode()  # 构建速度命令
            pump_controls[pump_name]['serial'].write(command)  # 发送速度命令
            # 更新泵的速度
            pump_controls[pump_name]['speed'] = speed
            print(f"{pump_name} speed set to {speed}")
        except Exception as e:
            print(f"Error setting speed for {pump_name}: {e}")
    else:
        print(f"Pump {pump_name} not found.")

def set_speeds(pump_name, i):
    if pump_name in pump_controls:
        try:
            speed = int(speed_entries[i].get())
            speed = max(0, min(1023, speed))  # 确保速度在0-1023范围内

            pump_controls[pump_name]['serial'].write(b'S\n')

            pump_controls[pump_name]['speed'] = speed
            command = f'V{speed}\n'.encode()  # 构建速度命令
            pump_controls[pump_name]['serial'].write(command)  # 通过串口发送速度命令
            print(f"{pump_name} speed set to {speed}")
        except ValueError:
            print(f"Invalid input for {pump_name}. Please enter a number.")
    else:
        print(f"Pump {pump_name} not found")


def set_auto_speeds(pump_name, speed):
    if pump_name in pump_controls:
        try:
            speed = max(0, min(1023, speed))  # 确保速度在0-1023范围内
            pump_controls[pump_name]['serial'].write(b'S\n')

            pump_controls[pump_name]['speed'] = speed
            command = f'V{speed}\n'.encode()  # 构建速度命令
            pump_controls[pump_name]['serial'].write(command)  # 通过串口发送速度命令
            print(f"{pump_name} speed set to {speed}")
        except ValueError:
            print(f"Invalid input for {pump_name}. Please enter a number.")
    else:
        print(f"Pump {pump_name} not found")

# 示例：给8个泵分别设置不同速度
def set_all_pump_speeds():
    for i, pump_name in enumerate(pump_controls):
        set_speeds(pump_name, i)

# The `stop_all_pumps` function sends a stop command (speed set to 0) to all pumps.
# It iterates over each pump in the `pump_controls` dictionary, checks if the serial connection is open,
# and writes a stop command ('0\n') to each pump via serial communication.
# This effectively stops the operation of all pumps, and the UI is updated to reflect this action.
def stop_all_pumps():
    for pump_name in pump_controls:
        ser = pump_controls[pump_name]['serial']
        if ser.isOpen():
            ser.write(b'T\n')  # 发送停止命令 'T'
    status_label.config(text="Stopped all pumps")

def stop_pump(pump_name):
    if pump_name in pump_controls:
        ser = pump_controls[pump_name]['serial']
        if ser.isOpen():
            try:
                ser.write(b'T\n')  # 发送停止命令 'T'
                print(f"{pump_name} has been stopped.")
            except Exception as e:
                print(f"Failed to stop {pump_name}: {e}")
        else:
            print(f"{pump_name}'s serial port is not open.")
    else:
        print(f"Pump {pump_name} not found.")


# 2. 修改传感器串口初始化函数，确保独占访问
def open_sensor_serial():
    """打开传感器串口"""
    global sensor_ser
    try:
        # 如果sensor_ser已经存在且打开，先关闭
        if sensor_ser and sensor_ser.is_open:
            sensor_ser.close()

        sensor_ser = serial.Serial(SENSOR_PORT, sensor_baudrate, timeout=sensor_timeout)
        print(f"成功打开传感器串口: {SENSOR_PORT}")
        return True
    except serial.SerialException as e:
        print(f"无法打开传感器串口: {e}")
        tkinter.messagebox.showerror("错误",
                                     f"无法打开传感器串口 {SENSOR_PORT}\n请确保：\n1. 串口未被其他程序占用\n2. 设备已正确连接\n3. 关闭其他可能使用该串口的程序")
        return False


def close_sensor_serial():
    """关闭传感器串口"""
    global sensor_ser
    if sensor_ser and sensor_ser.is_open:
        sensor_ser.close()
        sensor_ser = None
        print("传感器串口已关闭")


def send_sensor_hex_frame(hex_string):
    """发送16进制帧数据到传感器"""
    if sensor_ser and sensor_ser.is_open:
        try:
            byte_data = bytes.fromhex(hex_string)
            sensor_ser.write(byte_data)
            print(f"发送传感器命令: {hex_string}")
            return True
        except Exception as e:
            print(f"发送传感器命令错误: {e}")
            return False
    return False


def receive_sensor_data():
    """接收传感器返回的数据"""
    if sensor_ser and sensor_ser.is_open and sensor_ser.in_waiting > 0:
        try:
            data = sensor_ser.read(sensor_ser.in_waiting)
            return data.hex().upper()
        except Exception as e:
            print(f"接收传感器数据错误: {e}")
            return None
    return None


# 3. 修改传感器查询函数，确保使用正确的命令
def query_sensor_data():
    """传感器查询主循环"""
    global sensor_values, is_sensor_running

    while is_sensor_running:
        try:
            time.sleep(0.5)  # 每0.5秒查询一次

            # 确保发送正确的传感器查询命令
            command = "01 03 00 00 00 05 85 C9"
            print(f"发送传感器查询命令: {command}")

            if send_sensor_hex_frame(command):
                time.sleep(0.1)  # 等待响应

                response = receive_sensor_data()
                if response and len(response) >= 18:
                    print(f"接收到传感器数据: {response}")

                    # 解析传感器数据
                    sensor_values["pH"] = (int(response[6:10], 16)) / 100
                    sensor_values["temperature"] = (int(response[10:14], 16)) / 10
                    sensor_values["EC"] = (int(response[14:18], 16))

                    # 更新GUI显示
                    update_sensor_display()

                    print(
                        f"传感器数据: pH={sensor_values['pH']}, 温度={sensor_values['temperature']}, EC={sensor_values['EC']}")
                else:
                    print("传感器响应数据不完整或为空")
        except Exception as e:
            print(f"传感器查询错误: {e}")
            time.sleep(1)  # 出错时延长等待时间


def start_sensor_monitoring():
    """启动传感器监控"""
    global is_sensor_running, sensor_thread

    if not is_sensor_running:
        if open_sensor_serial():
            is_sensor_running = True
            sensor_thread = threading.Thread(target=query_sensor_data, daemon=True)
            sensor_thread.start()

            # 更新按钮状态
            btn_start_sensor.config(state='disabled')
            btn_stop_sensor.config(state='normal')
            sensor_status_label.config(text="传感器监控已启动", fg="green")

            print("传感器监控已启动")
        else:
            sensor_status_label.config(text="传感器串口打开失败", fg="red")


def stop_sensor_monitoring():
    """停止传感器监控"""
    global is_sensor_running, sensor_thread

    is_sensor_running = False

    if sensor_thread and sensor_thread.is_alive():
        sensor_thread.join(timeout=2)

    close_sensor_serial()

    # 更新按钮状态
    btn_start_sensor.config(state='normal')
    btn_stop_sensor.config(state='disabled')
    sensor_status_label.config(text="传感器监控已停止", fg="gray")

    print("传感器监控已停止")


def update_sensor_display():
    """更新传感器数据显示"""
    try:
        ph_value_label.config(text=f"pH: {sensor_values['pH']:.2f}")
        temp_value_label.config(text=f"温度: {sensor_values['temperature']:.1f}°C")
        ec_value_label.config(text=f"EC: {sensor_values['EC']}")
    except Exception as e:
        print(f"更新传感器显示错误: {e}")






# This code sets up the environment and GUI for testing ECAN communication.
# It initializes the ECAN library for communication with CAN devices and adjusts the system path
# if the script is running as a standalone executable (e.g., packaged with PyInstaller).
# The graphical user interface (GUI) is created using Tkinter, with the window being resizable
# and configured to use the Tix package for additional widget support.
# Additionally, variables are initialized to track the status of data reception across
# multiple CAN channels and to manage the connection status of the USB CAN device.
ecan = ECAN()
if hasattr(sys,'frozen'):
    os.environ['PATH']=sys._MEIPASS+":"+os.environ['PATH']
root = Tk()  # 初始化Tk()
root.title("EcanTest")
# root.geometry("800x1000")
root.resizable(width=TRUE, height=True)
root.tk.eval('package require Tix')
musbcanopen = False
rec_CAN1 = 1
rec_CAN2 = 1
rec_CAN3 = 1
rec_CAN4 = 1
rec_CAN5 = 1
rec_CAN6 = 1
'''
读取数据
'''

# This function, `ReadCAN`, is responsible for reading CAN messages from multiple CAN channels
# and displaying the received data in a GUI. It operates as follows:
# 1. Checks if the USB CAN device is open (indicated by `musbcanopen`).
# 2. Uses a loop to attempt reading messages up to 50 times.
# 3. For each loop iteration, it attempts to receive data from four CAN channels sequentially.
#    - It reads data from each channel using the `ecan.Receivce` function.
#    - If a message is received (`len > 0` and `ret == 1`), it processes the received data:
#        - Extracts time, ID, format (standard or extended), type (data or remote), and the message data.
#        - Constructs a string `mstr` that represents the message in a readable format.
#        - Updates the corresponding list in the GUI with the message, ensuring the list does not exceed 1000 items.
#    - Repeats this process for each of the four CAN channels.
# 4. After reading messages from all channels, a timer (`threading.Timer`) is set up to call `ReadCAN` again after 0.03 seconds.
#    - This effectively creates a loop where `ReadCAN` is called every 30 milliseconds, ensuring continuous reading of CAN data.
# 5. The use of `threading.Timer` means that this reading process runs in a separate thread, allowing the GUI and other processes to remain responsive.
# 6. The method uses global variables (`musbcanopen`, `rec_CAN1`, `rec_CAN2`, `rec_CAN3`, `rec_CAN4`) to track the state of the USB CAN device and the message counts for each channel.

def ReadCAN():
    global musbcanopen, rec_CAN1, rec_CAN2, rec_CAN3, rec_CAN4, rec_CAN5,rec_CAN6
    if (musbcanopen == True):
        scount = 0
        while (scount < 50):
            scount=scount+1
            len, rec, ret = ecan.Receivce(USBCAN2, DevIndex, Channel1, 1)
            if (len > 0 and ret == 1):
                mstr = "Rec: " + str(rec_CAN1)
                rec_CAN1 = rec_CAN1 + 1
                if rec[0].TimeFlag == 0:
                    mstr = mstr + " Time: "
                else:
                    mstr = mstr + " Time:" + hex(rec[0].TimeStamp).zfill(8)
                if rec[0].ExternFlag == 0:
                    mstr = mstr + " ID:" + hex(rec[0].ID).zfill(3) + " Format:Stand "
                else:
                    mstr = mstr + " ID:" + hex(rec[0].ID).zfill(8) + " Format:Exten "
                if rec[0].RemoteFlag == 0:
                    mstr = mstr + " Type:Data " + " Data: "
                    for i in range(0, rec[0].DataLen):
                        mstr = mstr + hex(rec[0].data[i]).zfill(2) + " "
                else:
                    mstr = mstr + " Type:Romte " + " Data: Remote Request"

                # if listreadcan1.size() > 1000:
                #     listreadcan1.delete(0, END)
                # listreadcan1.insert("end", mstr)
                # listreadcan1.see(listreadcan1.size())

            len2, rec2, ret2 = ecan.Receivce(USBCAN2, DevIndex, Channel2, 1)
            if (len2 > 0 and ret2 == 1):
                mstr = "Rec: " + str(rec_CAN2)
                rec_CAN2 = rec_CAN2 + 1
                if rec2[0].TimeFlag == 0:
                    mstr = mstr + " Time: "
                else:
                    mstr = mstr + " Time:" + hex(rec2[0].TimeStamp).zfill(8)
                if rec2[0].ExternFlag == 0:
                    mstr = mstr + " ID:" + hex(rec2[0].ID).zfill(3) + " Format:Stand "
                else:
                    mstr = mstr + " ID:" + hex(rec2[0].ID).zfill(8) + " Format:Exten "
                if rec2[0].RemoteFlag == 0:
                    mstr = mstr + " Type:Data " + " Data: "
                    for i in range(0, rec2[0].DataLen):
                        mstr = mstr + hex(rec2[0].data[i]).zfill(2) + " "
                else:
                    mstr = mstr + " Type:Romte " + " Data: Remote Request"



            len3, rec3, ret3 = ecan.Receivce(USBCAN2, DevIndex1, Channel3, 1)
            if (len3 > 0 and ret3 == 1):
                mstr = "Rec: " + str(rec_CAN3)
                rec_CAN3 = rec_CAN3 + 1
                if rec3[0].TimeFlag == 0:
                    mstr = mstr + " Time: "
                else:
                    mstr = mstr + " Time:" + hex(rec3[0].TimeStamp).zfill(8)
                if rec3[0].ExternFlag == 0:
                    mstr = mstr + " ID:" + hex(rec3[0].ID).zfill(3) + " Format:Stand "
                else:
                       mstr = mstr + " ID:" + hex(rec3[0].ID).zfill(8) + " Format:Exten "
                if rec3[0].RemoteFlag == 0:
                    mstr = mstr + " Type:Data " + " Data: "
                    for i in range(0, rec3[0].DataLen):
                        mstr = mstr + hex(rec3[0].data[i]).zfill(2) + " "
                else:
                     mstr = mstr + " Type:Romte " + " Data: Remote Request"



            len4, rec4, ret4 = ecan.Receivce(USBCAN2, DevIndex1, Channel4, 1)
            if (len4 > 0 and ret4 == 1):
                mstr = "Rec: " + str(rec_CAN4)
                rec_CAN4 = rec_CAN4 + 1
                if rec4[0].TimeFlag == 0:
                    mstr = mstr + " Time: "
                else:
                    mstr = mstr + " Time:" + hex(rec4[0].TimeStamp).zfill(8)
                if rec4[0].ExternFlag == 0:
                    mstr = mstr + " ID:" + hex(rec4[0].ID).zfill(3) + " Format:Stand "
                else:
                    mstr = mstr + " ID:" + hex(rec4[0].ID).zfill(8) + " Format:Exten "
                if rec4[0].RemoteFlag == 0:
                    mstr = mstr + " Type:Data " + " Data: "
                    for i in range(0, rec4[0].DataLen):
                        mstr = mstr + hex(rec4[0].data[i]).zfill(2) + " "
                else:
                    mstr = mstr + " Type:Romte " + " Data: Remote Request"



            len5, rec5, ret5 = ecan.Receivce(USBCAN2, DevIndex2, Channel5, 1)
            if (len5 > 0 and ret5 == 1):
                mstr = "Rec: " + str(rec_CAN5)
                rec_CAN5 = rec_CAN5 + 1
                if rec5[0].TimeFlag == 0:
                    mstr = mstr + " Time: "
                else:
                    mstr = mstr + " Time:" + hex(rec5[0].TimeStamp).zfill(8)
                if rec5[0].ExternFlag == 0:
                    mstr = mstr + " ID:" + hex(rec5[0].ID).zfill(3) + " Format:Stand "
                else:
                    mstr = mstr + " ID:" + hex(rec5[0].ID).zfill(8) + " Format:Exten "
                if rec5[0].RemoteFlag == 0:
                    mstr = mstr + " Type:Data " + " Data: "
                for i in range(0, rec5[0].DataLen):
                    mstr = mstr + hex(rec5[0].data[i]).zfill(2) + " "
                else:
                    mstr = mstr + " Type:Romte " + " Data: Remote Request"



                len6, rec6, ret6 = ecan.Receivce(USBCAN2, DevIndex2, Channel6, 1)
                if (len6 > 0 and ret6 == 1):
                    mstr = "Rec: " + str(rec_CAN6)
                    rec_CAN6 = rec_CAN6 + 1
                    if rec6[0].TimeFlag == 0:
                        mstr = mstr + " Time: "
                    else:
                        mstr = mstr + " Time:" + hex(rec6[0].TimeStamp).zfill(8)
                    if rec6[0].ExternFlag == 0:
                        mstr = mstr + " ID:" + hex(rec6[0].ID).zfill(3) + " Format:Stand "
                    else:
                        mstr = mstr + " ID:" + hex(rec6[0].ID).zfill(8) + " Format:Exten "
                    if rec6[0].RemoteFlag == 0:
                        mstr = mstr + " Type:Data " + " Data: "
                    for i in range(0, rec6[0].DataLen):
                        mstr = mstr + hex(rec6[0].data[i]).zfill(2) + " "
                    else:
                        mstr = mstr + " Type:Romte " + " Data: Remote Request"







# The `caninit` function initializes the CAN communication with up to four CAN channels and manages the connection state.
# It performs the following steps:
# 1. Checks if the CAN device is already open (`musbcanopen`). If not, proceeds to initialize the CAN channels.
# 2. Sets up the CAN device configuration (`INIT_CONFIG`), including acceptance code, mask, filter, and retrieves baud rates for each CAN channel.
# 3. Opens the CAN device and checks if the operation is successful.
# 4. Initializes CAN1 and CAN2 on `DevIndex` using the specified timing parameters for each channel.
#    - If any initialization fails, it displays an error message and closes the device.
# 5. Starts communication for CAN1 and CAN2, and checks for successful start-up.
#    - If starting fails, it displays an error message and closes the device.
# 6. Repeats steps 3-5 for CAN3 and CAN4 on `DevIndex1`.
# 7. If all initialization and start-up operations are successful:
#    - Sets `musbcanopen` to `True` to indicate that the CAN devices are open.
#    - Resets message counters (`rec_CAN1`, `rec_CAN2`, `rec_CAN3`, `rec_CAN4`) for each channel.
#    - Updates the GUI to reflect the device's open state, enabling buttons for sending and reading CAN messages.
#    - Starts a new timer thread to call `ReadCAN` every 0.03 seconds for continuous data reading.
# 8. If the device is already open (`musbcanopen` is `True`), it closes the CAN devices for both `DevIndex` and `DevIndex1`.
#    - Sets `musbcanopen` to `False`, updates the GUI to reflect the device's closed state, and disables the send and read buttons.
# This function ensures that the CAN devices are properly opened, configured, and can continuously read data from the CAN channels,
# or closes the devices and cleans up resources if the devices are no longer needed.

def caninit():
    global musbcanopen, t, rec_CAN1, rec_CAN2, rec_CAN3, rec_CAN4, rec_CAN5, rec_CAN6
    if (musbcanopen == False):
        initconfig = INIT_CONFIG()
        initconfig.acccode = 0  # Setting the acceptance code
        initconfig.accmask = 0xFFFFFFFF  # Setting the shielding code
        initconfig.filter = 0  # Setting Filter Enable
        # mbaudcan1 = baudvaluecan1.get()
        mbaudcan1 = "250k"
        mbaudcan2 = "250k"
        mbaudcan3 = "250k"
        mbaudcan4 = "250k"
        mbaudcan5 = "250k"
        mbaudcan6 = "250k"

        # Turn on the device
        if (ecan.OpenDevice(USBCAN2, DevIndex) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "OpenDevice Failed!")
            return

        # Initialize CAN1
        initconfig.timing0, initconfig.timing1 = getTiming(mbaudcan1)
        initconfig.mode = 0
        if (ecan.InitCan(USBCAN2, DevIndex, Channel1, initconfig) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "InitCan CAN1 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex)
            return
        # Initialize CAN2
        initconfig.timing0, initconfig.timing1 = getTiming(mbaudcan2)
        if (ecan.InitCan(USBCAN2, DevIndex, Channel2, initconfig) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "InitCan CAN2 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex)
            return

        if (ecan.StartCan(USBCAN2, DevIndex, Channel1) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "StartCan CAN1 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex)
            return
        if (ecan.StartCan(USBCAN2, DevIndex, Channel2) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "StartCan CAN2 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex)
            return

        # Turn on the device
        if (ecan.OpenDevice(USBCAN2, DevIndex1) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "OpenDevice1 Failed!")
            return
        # Initialize CAN3
        initconfig.timing0, initconfig.timing1 = getTiming(mbaudcan3)
        initconfig.mode = 0
        if (ecan.InitCan(USBCAN2, DevIndex1, Channel3, initconfig) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "InitCan CAN3 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex1)
            return
        # Initialize CAN4
        initconfig.timing0, initconfig.timing1 = getTiming(mbaudcan4)
        if (ecan.InitCan(USBCAN2, DevIndex1, Channel4, initconfig) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "InitCan CAN4 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex1)
            return

        if (ecan.StartCan(USBCAN2, DevIndex1, Channel3) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "StartCan CAN3 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex1)
            return
        if (ecan.StartCan(USBCAN2, DevIndex1, Channel4) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "StartCan CAN4 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex1)
            return

        # Turn on the device
        if (ecan.OpenDevice(USBCAN2, DevIndex2) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "OpenDevice Failed!")
            return
        # Initialize CAN3
        initconfig.timing0, initconfig.timing1 = getTiming(mbaudcan5)
        initconfig.mode = 0
        if (ecan.InitCan(USBCAN2, DevIndex2, Channel5, initconfig) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "InitCan CAN5 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex1)
            return
        if (ecan.InitCan(USBCAN2, DevIndex2, Channel6, initconfig) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "InitCan CAN6 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex1)
            return

        if (ecan.StartCan(USBCAN2, DevIndex2, Channel5) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "StartCan CAN5 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex2)
            return
        if (ecan.StartCan(USBCAN2, DevIndex2, Channel6) != STATUS_OK):
            tkinter.messagebox.showinfo("ERROR", "StartCan CAN6 Failed!")
            ecan.CloseDevice(USBCAN2, DevIndex1)
            return

        musbcanopen = True
        rec_CAN1 = 1
        rec_CAN2 = 1
        rec_CAN3 = 1
        rec_CAN4 = 1
        rec_CAN5 = 1
        rec_CAN6 = 1

        # btopen.configure(text="关闭设备")
        # btauto.configure(text="AUTO Control")
        # btreadinfo.configure(state='normal')
        # bt_send_CAN1.configure(state='normal')
        # bt_send_CAN2.configure(state='normal')
        # bt_send_CAN3.configure(state='normal')
        # bt_send_CAN4.configure(state='normal')
        # bt_send_CAN5.configure(state='normal')
        # bt_send_CAN6.configure(state='normal')
    else:
        musbcanopen = False
        ecan.CloseDevice(USBCAN2, DevIndex)
        ecan.CloseDevice(USBCAN2, DevIndex1)
        ecan.CloseDevice(USBCAN2, DevIndex2)
        # btopen.configure(text="打开设备")
        # btauto.configure(text="AUTO Control")
        # lbsn.configure(text="SN:")
        # btreadinfo.configure(state='disabled')
        # bt_send_CAN1.configure(state='disabled')
        # bt_send_CAN2.configure(state='disabled')
        # bt_send_CAN3.configure(state='disabled')
        # bt_send_CAN4.configure(state='disabled')
        # bt_send_CAN5.configure(state='disabled')
        # bt_send_CAN6.configure(state='disabled')


'''
读取SN号码
'''

# The `readmess` function is used to read information from the CAN device after it has been opened.
# It performs the following steps:
# 1. Checks if the CAN device is open by verifying the `musbcanopen` flag.
#    - If the device is not open (`musbcanopen == False`), it displays an error message using a message box,
#      indicating that the device needs to be opened first.
# 2. If the device is open, it calls the `ReadBoardInfo` method from the `ecan` object to retrieve the board's information.
#    - The function reads information like the serial number (SN) of the CAN device.
#    - The SN is stored in the `str_Serial_Num` attribute of the `mboardinfo` structure as ASCII codes.
# 3. If the read operation is successful (`ret == STATUS_OK`):
#    - It converts the ASCII codes from `str_Serial_Num` into a string representation of the serial number.
#    - Updates the label `lbsn` in the GUI to display the serial number (SN).
# 4. If the read operation fails, it updates the `lbsn` label to indicate that reading the board information failed.
# This function ensures that the user can only attempt to read device information if the device is already open,
# providing feedback through the GUI and helping ensure the correct sequence of operations.

def readmess():
    global musbcanopen
    if (musbcanopen == False):
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        mboardinfo, ret = ecan.ReadBoardInfo(USBCAN2, DevIndex)  # 读取设备信息需要在打开设备后执行
        if ret == STATUS_OK:
            mstr = ""
            for i in range(0, 10):
                mstr = mstr + chr(mboardinfo.str_Serial_Num[i])  # 结构体中str_Serial_Num内部存放存放SN号的ASC码
            lbsn.configure(text="SN:" + mstr)

        else:
            lbsn.configure(text="Read info Fault")

# The `getTiming` function returns timing parameters for setting the baud rate of a CAN channel.
# It takes a single argument `mbaud`, which is a string representing the desired baud rate (e.g., "1M", "500k").
# Depending on the specified baud rate, it returns a tuple containing two timing values (`timing0` and `timing1`).
# These timing values are used to configure the CAN controller for the specified baud rate.
# Each baud rate corresponds to a specific pair of timing values, which adjust the bit timing segments of the CAN protocol.
# The function supports a range of common CAN baud rates, such as "1M" (1 Mbps), "500k" (500 kbps), "250k" (250 kbps), etc.
# If the input baud rate matches one of the predefined options, the corresponding timing values are returned.
# These values are then used in the initialization of the CAN communication to ensure proper data transmission speed.

def getTiming(mbaud):
    if mbaud == "1M":
        return 0, 0x14
    if mbaud == "800k":
        return 0, 0x16
    if mbaud == "666k":
        return 0x80, 0xb6
    if mbaud == "500k":
        return 0, 0x1c
    if mbaud == "400k":
        return 0x80, 0xfa
    if mbaud == "250k":
        return 0x01, 0x1c
    if mbaud == "200k":
        return 0x81, 0xfa
    if mbaud == "125k":
        return 0x03, 0x1c
    if mbaud == "100k":
        return 0x04, 0x1c
    if mbaud == "80k":
        return 0x83, 0xff
    if mbaud == "50k":
        return 0x09, 0x1c

def valveswitch(target_pole):
    global mani,valve_ser
    send_hex_frame(valve_ser,getcommand(mani[target_pole-1]))

def injct_pump_input():
    updatecan(DevIndex1, Channel3, 16   )
    pump_controls["Pump5"]['serial'].write(b'R\n')
    pump_controls["Pump5"]['serial'].write(b'A\n')

def injct_pump_output():
    updatecan(DevIndex1, Channel3, 32)
    pump_controls["Pump5"]['serial'].write(b'C\n')
    pump_controls["Pump5"]['serial'].write(b'A\n')
# def clearcan1():
#     listreadcan1.delete(0, END)

# def clearcan2():
#     listreadcan2.delete(0, END)
#
# def clearcan3():
#     listreadcan3.delete(0, END)
#
# def clearcan4():
#     listreadcan4.delete(0, END)
#
# def clearcan5():
#     listreadcan5.delete(0, END)
#
# def clearcan6():
#     listreadcan6.delete(0, END)

def updatecan(Index,Channel,state):
    global  musbcanopen,statecan1
    if (musbcanopen == False):
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        canobj = CAN_OBJ()
        canobj.ID = int("00000101", 16)
        canobj.DataLen = int(1)
        canobj.data[0] = int(state)
        canobj.ExternFlag = 0
        canobj.RemoteFlag = 0
        ecan.Tramsmit(USBCAN2, Index, Channel, canobj)

def count(k):
    global statematrix,selected_btn,buttons
    i = realist[k]//4
    j = realist[k]%4
    if statematrix[i][j] == 0:
        statematrix[i][j] = 1
        buttons[k].config(bg="red")
        selected_btn.add(k)
    else:
        statematrix[i][j] = 0
        buttons[k].config(bg="SystemButtonFace")
        selected_btn.remove(k)

def setbutton():
    global selected_btn,buttons
    for item in selected_btn:
        buttons[item].config(bg="SystemButtonFace")

def getstate():
    global statecan, statematrix
    for i in range(6):
        statecan[i]=0
        for j in range(4):
            if i==2:
                statecan[i]+=statematrix[i][j]*pow(2,j+2)
            else:
                statecan[i] += statematrix[i][j] * pow(2, j)
    statematrix = np.zeros((6,4), dtype=int)

def turnvalve():
    global musbcanopen,statecan
    if (musbcanopen == False):
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        getstate()
        updatecan(DevIndex, Channel1,statecan[0])
        updatecan(DevIndex, Channel2, statecan[1])
        updatecan(DevIndex1, Channel3, statecan[2])
        updatecan(DevIndex1, Channel4, statecan[3])
        updatecan(DevIndex2, Channel5, statecan[4])
        updatecan(DevIndex2, Channel6, statecan[5])
        setbutton()

def turn_on_all():
    updatecan(DevIndex, Channel1, 15)
    updatecan(DevIndex, Channel2, 15)
    updatecan(DevIndex1, Channel3, 24)
    updatecan(DevIndex1, Channel4, 15)
    updatecan(DevIndex2, Channel5, 15)
    updatecan(DevIndex2, Channel6, 15)

def turn_off_all():
    updatecan(DevIndex, Channel1, 0)
    updatecan(DevIndex, Channel2, 0)
    updatecan(DevIndex1, Channel3, 0)
    updatecan(DevIndex1, Channel4, 0)
    updatecan(DevIndex2, Channel5, 0)
    updatecan(DevIndex2, Channel6, 0)
def S1():
    global statecan,statematrix
    S1usedvalve=["CV_01_01","CV_01_02","CV_01_03","sampleport02","sampleport03"]
    stop_all_pumps()
    time.sleep(0.1)
    for item in S1usedvalve:
        i = realist[namelist.index(item)] // 4
        j = realist[namelist.index(item)] % 4
        statematrix[i][j] = 1
    getstate()
    updatecan(DevIndex, Channel1, statecan[0])
    updatecan(DevIndex, Channel2, statecan[1])
    updatecan(DevIndex1, Channel3, statecan[2])
    updatecan(DevIndex1, Channel4, statecan[3])
    updatecan(DevIndex2, Channel5, statecan[4])
    updatecan(DevIndex2, Channel6, statecan[5])
    time.sleep(0.1)
    turn_on_pump("Pump4", 500,  "1")
    turn_on_pump("Pump6", 500,  "1")
    turn_on_pump("Pump10", 500,  "1")
    turn_on_pump("Pump11", 500,  "1")
    turn_on_pump("Pump3", 500,  "1")
    turn_on_pump("Pump9", 500,  "0")

def S2():
    global statecan,statematrix
    S2usedvalve=["IV_01_04","IV_01_07","OV_01_03","OV_01_08","CV_01_01","CV_01_03","CV_01_04"]
    stop_all_pumps()
    time.sleep(0.1)
    for item in S2usedvalve:
        i = realist[namelist.index(item)] // 4
        j = realist[namelist.index(item)] % 4
        statematrix[i][j] = 1
    getstate()
    updatecan(DevIndex, Channel1, statecan[0])
    updatecan(DevIndex, Channel2, statecan[1])
    updatecan(DevIndex1, Channel3, statecan[2])
    updatecan(DevIndex1, Channel4, statecan[3])
    updatecan(DevIndex2, Channel5, statecan[4])
    updatecan(DevIndex2, Channel6, statecan[5])
    time.sleep(0.1)
    turn_on_pump("Pump1",500,  "1")
    turn_on_pump("Pump2", 500,  "1")
    turn_on_pump("Pump4", 500,  "1")
    turn_on_pump("Pump7", 500,  "1")
    turn_on_pump("Pump8", 500,  "1")
    turn_on_pump("Pump10", 500,  "1")
    turn_on_pump("Pump11", 500,  "1")

def S3():
    global statecan,statematrix
    S3usedvalve=["IV_01_02","IV_01_05","OV_01_01","OV_01_06","CV_01_02","CV_01_03","CV_01_04"]
    stop_all_pumps()
    time.sleep(0.1)
    for item in S3usedvalve:
        i = realist[namelist.index(item)] // 4
        j = realist[namelist.index(item)] % 4
        statematrix[i][j] = 1
    getstate()
    updatecan(DevIndex, Channel1, statecan[0])
    updatecan(DevIndex, Channel2, statecan[1])
    updatecan(DevIndex1, Channel3, statecan[2])
    updatecan(DevIndex1, Channel4, statecan[3])
    updatecan(DevIndex2, Channel5, statecan[4])
    updatecan(DevIndex2, Channel6, statecan[5])
    time.sleep(0.1)
    turn_on_pump("Pump1", 500,  "1")
    turn_on_pump("Pump2", 500,  "1")
    turn_on_pump("Pump6", 500,  "1")
    turn_on_pump("Pump7", 500,  "1")
    turn_on_pump("Pump8", 500,  "1")
    turn_on_pump("Pump10", 500,  "1")
    turn_on_pump("Pump11", 500,  "1")

def S4():
    global statecan,statematrix
    S4usedvalve=["IV_01_08","IV_01_03","OV_01_07","OV_01_04","CV_01_01","CV_01_02","CV_01_03"]
    stop_all_pumps()
    time.sleep(0.1)
    for item in S4usedvalve:
        i = realist[namelist.index(item)] // 4
        j = realist[namelist.index(item)] % 4
        statematrix[i][j] = 1
    getstate()
    updatecan(DevIndex, Channel1, statecan[0])
    updatecan(DevIndex, Channel2, statecan[1])
    updatecan(DevIndex1, Channel3, statecan[2])
    updatecan(DevIndex1, Channel4, statecan[3])
    updatecan(DevIndex2, Channel5, statecan[4])
    updatecan(DevIndex2, Channel6, statecan[5])
    time.sleep(0.1)
    turn_on_pump("Pump1", 500,  "1")
    turn_on_pump("Pump2", 500,  "1")
    turn_on_pump("Pump4", 500,  "1")
    turn_on_pump("Pump6", 500,  "1")
    turn_on_pump("Pump7", 500,  "1")
    turn_on_pump("Pump8", 500,  "1")
    turn_on_pump("Pump10", 500,  "1")

def S5():
    global statecan,statematrix
    S5usedvalve=["IV_01_06","IV_01_01","OV_01_05","OV_01_02","CV_01_01","CV_01_02","CV_01_04"]
    stop_all_pumps()
    time.sleep(0.1)
    for item in S5usedvalve:
        i = realist[namelist.index(item)] // 4
        j = realist[namelist.index(item)] % 4
        statematrix[i][j] = 1
    getstate()
    updatecan(DevIndex, Channel1, statecan[0])
    updatecan(DevIndex, Channel2, statecan[1])
    updatecan(DevIndex1, Channel3, statecan[2])
    updatecan(DevIndex1, Channel4, statecan[3])
    updatecan(DevIndex2, Channel5, statecan[4])
    updatecan(DevIndex2, Channel6, statecan[5])
    time.sleep(0.1)
    turn_on_pump("Pump1", 500,  "1")
    turn_on_pump("Pump2", 500,  "1")
    turn_on_pump("Pump4", 500,  "1")
    turn_on_pump("Pump6", 500,  "1")
    turn_on_pump("Pump7", 500,  "1")
    turn_on_pump("Pump8", 500,  "1")
    turn_on_pump("Pump11", 500,  "1 ")

def stop_system():
    stop_all_pumps()
    turn_off_all()

def step1():
    global musbcanopen, running1 ,start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running1:
            running1 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump1', speed) # 设置泵1的速度为500
            stop_pump('Pump2') # 设置泵2的速度为500
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            set_speed('Pump4', speed)
            stop_pump('Pump5')  # 设置泵1的速度为500
            set_speed('Pump6', speed)  # 设置泵2的速度为500
            set_speed('Pump7', speed)  # 设置泵3的速度为500
            stop_pump('Pump8')
            set_speed('Pump9', speed)  # 设置泵1的速度为500
            set_speed('Pump10', speed)  # 设置泵2的速度为500
            stop_pump('Pump11') # 设置泵3的速度为500
            set_speed('Pump12', speed)
        else:   # 如果已经运行，则停止
            running1 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step1运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump1')
            stop_pump('Pump2')
            stop_pump('Pump3')
            stop_pump('Pump4')
            stop_pump('Pump5')
            stop_pump('Pump6')
            stop_pump('Pump7')
            stop_pump('Pump8')
            stop_pump('Pump9')
            stop_pump('Pump10')
            stop_pump('Pump11')
            stop_pump('Pump12')

def step2():
    global musbcanopen, running2, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running2:
            running2 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x44, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            stop_pump('Pump1')  # 设置泵1的速度为500
            set_speed('Pump2', speed)  # 设置泵2的速度为500
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            stop_pump('Pump4')
            set_speed('Pump5', speed)  # 设置泵5的速度为500
            set_speed('Pump6', speed)  # 设置泵6的速度为500
            stop_pump('Pump7')  # 停止泵7
            set_speed('Pump8', speed)
            set_speed('Pump9', speed)  # 设置泵9的速度为500
            stop_pump('Pump10')  # 停止泵10
            set_speed('Pump11', speed)  # 设置泵11的速度为500
            set_speed('Pump12', speed)
        else:   # 如果已经运行，则停止
            running2 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step2运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump1')
            stop_pump('Pump2')
            stop_pump('Pump3')
            stop_pump('Pump4')
            stop_pump('Pump5')
            stop_pump('Pump6')
            stop_pump('Pump7')
            stop_pump('Pump8')
            stop_pump('Pump9')
            stop_pump('Pump10')
            stop_pump('Pump11')
            stop_pump('Pump12')

def step3():
    global musbcanopen, running3, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running3:
            running3 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump1', speed)  # 设置泵1的速度为500
            stop_pump('Pump2')  # 停止泵2
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            set_speed('Pump4', speed)
            stop_pump('Pump5')  # 停止泵5
            set_speed('Pump6', speed)  # 设置泵6的速度为500
            set_speed('Pump7', speed)  # 设置泵7的速度为500
            stop_pump('Pump8')  # 停止泵8
            set_speed('Pump9', speed)  # 设置泵9的速度为500
            set_speed('Pump10', speed)  # 设置泵10的速度为500
            stop_pump('Pump11')  # 停止泵11
            set_speed('Pump12', speed)

        else:   # 如果已经运行，则停止
            running3 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step3运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump1')
            stop_pump('Pump2')
            stop_pump('Pump3')
            stop_pump('Pump4')
            stop_pump('Pump5')
            stop_pump('Pump6')
            stop_pump('Pump7')
            stop_pump('Pump8')
            stop_pump('Pump9')
            stop_pump('Pump10')
            stop_pump('Pump11')
            stop_pump('Pump12')


def step4():
    global musbcanopen, running4, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running4:
            running4 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x21, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump1', speed)  # 设置泵1的速度为500
            stop_pump('Pump2')  # 停止泵2
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            set_speed('Pump4', speed)
            stop_pump('Pump5')  # 停止泵5
            set_speed('Pump6', speed)  # 设置泵6的速度为500
            set_speed('Pump7', speed)  # 设置泵7的速度为500
            stop_pump('Pump8')  # 停止泵8
            set_speed('Pump9', speed)  # 设置泵9的速度为500
            set_speed('Pump10', speed)  # 设置泵10的速度为500
            stop_pump('Pump11')  # 停止泵11
            set_speed('Pump12', speed)

        else:  # 如果已经运行，则停止
            running4 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step4运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump1')
            stop_pump('Pump2')
            stop_pump('Pump3')
            stop_pump('Pump4')
            stop_pump('Pump5')
            stop_pump('Pump6')
            stop_pump('Pump7')
            stop_pump('Pump8')
            stop_pump('Pump9')
            stop_pump('Pump10')
            stop_pump('Pump11')
            stop_pump('Pump12')


def step5():
    global musbcanopen, running5, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running5:
            running5 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x0A, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            stop_pump('Pump1')  # 停止泵1
            stop_pump('Pump2')  # 停止泵2
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            stop_pump('Pump4')  # 停止泵4
            stop_pump('Pump5')  # 停止泵5
            set_speed('Pump6', speed)  # 设置泵6的速度为500
            stop_pump('Pump7')  # 停止泵7
            stop_pump('Pump8')  # 停止泵8
            set_speed('Pump9', speed)  # 设置泵9的速度为500
            stop_pump('Pump10')  # 停止泵10
            stop_pump('Pump11')  # 停止泵11
            set_speed('Pump12', speed)  # 设置泵12的速度为500

        else:  # 如果已经运行，则停止
            running5 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step5运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump1')
            stop_pump('Pump2')
            stop_pump('Pump3')
            stop_pump('Pump4')
            stop_pump('Pump5')
            stop_pump('Pump6')
            stop_pump('Pump7')
            stop_pump('Pump8')
            stop_pump('Pump9')
            stop_pump('Pump10')
            stop_pump('Pump11')
            stop_pump('Pump12')

def step6():
    global musbcanopen, running6, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running6:
            running6 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x11, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump1', speed)  # 设置泵1的速度为500
            stop_pump('Pump2')  # 停止泵2
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            set_speed('Pump4', speed)
            stop_pump('Pump5')  # 停止泵5
            set_speed('Pump6', speed)  # 设置泵6的速度为500
            set_speed('Pump7', speed)  # 设置泵7的速度为500
            stop_pump('Pump8')  # 停止泵8
            set_speed('Pump9', speed)  # 设置泵9的速度为500
            set_speed('Pump10', speed)  # 设置泵10的速度为500
            stop_pump('Pump11')  # 停止泵11
            set_speed('Pump12', speed)


        else:  # 如果已经运行，则停止
            running6 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step6运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump1')
            stop_pump('Pump2')
            stop_pump('Pump3')
            stop_pump('Pump4')
            stop_pump('Pump5')
            stop_pump('Pump6')
            stop_pump('Pump7')
            stop_pump('Pump8')
            stop_pump('Pump9')
            stop_pump('Pump10')
            stop_pump('Pump11')
            stop_pump('Pump12')

def step01():
    global musbcanopen, running01, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running01:
            running01 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump10', speed)  # 设置泵10的速度为500
            set_speed('Pump12', speed)


        else:  # 如果已经运行，则停止
            running01 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step01运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump10')
            stop_pump('Pump12')

def step02():
    global musbcanopen, running02, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running02:
            running02 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump7', speed)  # 设置泵10的速度为500
            set_speed('Pump9', speed)


        else:  # 如果已经运行，则停止
            running02 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step02运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump7')
            stop_pump('Pump9')


def step03():
    global musbcanopen, running03, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running03:
            running03 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump4', speed)  # 设置泵10的速度为500
            set_speed('Pump6', speed)


        else:  # 如果已经运行，则停止
            running03 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step03运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump4')
            stop_pump('Pump6')

def step04():
    global musbcanopen, running04, start_time
    if not musbcanopen:
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:
        if not running04:
            running04 = True
            start_time = time.time()
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump1', speed)  # 设置泵10的速度为500
            set_speed('Pump3', speed)


        else:  # 如果已经运行，则停止
            running04 = False
            elapsed_time = time.time() - start_time  # 计算运行时间
            print(f"step04运行时间: {elapsed_time:.2f} 秒")  # 打印运行时间

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            # 这里可以执行停止CAN传输的操作，假设函数已定义
            stop_pump('Pump1')
            stop_pump('Pump3')


def sendauto():
    global musbcanopen, X
    if (musbcanopen == False):
        tkinter.messagebox.showinfo("ERROR", "请先打开设备")
    else:

        canobj = CAN_OBJ()   # 首先全打开
        canobj.ID = 0x101
        canobj.DataLen = 8
        canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
        canobj.RemoteFlag = 0
        canobj.ExternFlag = 0
        ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

        speed = 1500  # 固定速度
        set_speed('Pump1', speed) # 设置泵1的速度为500
        stop_pump('Pump2') # 设置泵2的速度为500
        set_speed('Pump3', speed)  # 设置泵3的速度为500
        set_speed('Pump4', speed)
        stop_pump('Pump5')  # 设置泵1的速度为500
        set_speed('Pump6', speed)  # 设置泵2的速度为500
        set_speed('Pump7', speed)  # 设置泵3的速度为500
        stop_pump('Pump8')
        set_speed('Pump9', speed)  # 设置泵1的速度为500
        set_speed('Pump10', speed)  # 设置泵2的速度为500
        stop_pump('Pump11') # 设置泵3的速度为500
        set_speed('Pump12', speed)

        time.sleep(10)


        canobj = CAN_OBJ()   # 关闭第一列
        canobj.ID = 0x101
        canobj.DataLen = 8
        canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
        canobj.RemoteFlag = 0
        canobj.ExternFlag = 0
        ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)

        speed = 1500  # 固定速度
        set_speed('Pump1', speed) # 设置泵1的速度为500
        stop_pump('Pump2') # 设置泵2的速度为500
        set_speed('Pump3', speed)  # 设置泵3的速度为500
        set_speed('Pump4', speed)
        stop_pump('Pump5')  # 设置泵1的速度为500
        set_speed('Pump6', speed)  # 设置泵2的速度为500
        set_speed('Pump7', speed)  # 设置泵3的速度为500
        stop_pump('Pump8')
        set_speed('Pump9', speed)  # 设置泵1的速度为500
        stop_pump('Pump10')  # 设置泵2的速度为500
        stop_pump('Pump11') # 设置泵3的速度为500
        stop_pump('Pump12')

        time.sleep(2)

        canobj = CAN_OBJ()   # 关闭第二列
        canobj.ID = 0x101
        canobj.DataLen = 8
        canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
        canobj.RemoteFlag = 0
        canobj.ExternFlag = 0
        ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)

        stop_pump('Pump7') # 设置泵3的速度为500
        stop_pump('Pump9')

        time.sleep(2)

        canobj = CAN_OBJ()   # 关闭第三列
        canobj.ID = 0x101
        canobj.DataLen = 8
        canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
        canobj.RemoteFlag = 0
        canobj.ExternFlag = 0
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)

        stop_pump('Pump4') # 设置泵3的速度为500
        stop_pump('Pump6')

        time.sleep(2)

        canobj = CAN_OBJ()   # 关闭第四列
        canobj.ID = 0x101
        canobj.DataLen = 8
        canobj.data[:] = (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
        canobj.RemoteFlag = 0
        canobj.ExternFlag = 0
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

        stop_pump('Pump1') # 设置泵3的速度为500
        stop_pump('Pump3')

        time.sleep(2)

        canobj = CAN_OBJ()   # 再次全打开
        canobj.ID = 0x101
        canobj.DataLen = 8
        canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
        canobj.RemoteFlag = 0
        canobj.ExternFlag = 0
        ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

        speed = 1500  # 固定速度
        set_speed('Pump1', speed) # 设置泵1的速度为500
        stop_pump('Pump2') # 设置泵2的速度为500
        set_speed('Pump3', speed)  # 设置泵3的速度为500
        set_speed('Pump4', speed)
        stop_pump('Pump5')  # 设置泵1的速度为500
        set_speed('Pump6', speed)  # 设置泵2的速度为500
        set_speed('Pump7', speed)  # 设置泵3的速度为500
        stop_pump('Pump8')
        set_speed('Pump9', speed)  # 设置泵1的速度为500
        set_speed('Pump10', speed)  # 设置泵2的速度为500
        stop_pump('Pump11') # 设置泵3的速度为500
        set_speed('Pump12', speed)

        time.sleep(10)


        canobj = CAN_OBJ()
        canobj.ID = 0x101
        canobj.DataLen = 8
        canobj.data[:] = (0x44, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
        canobj.RemoteFlag = 0
        canobj.ExternFlag = 0
        ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

        speed = 1500  # 固定速度
        stop_pump('Pump1') # 设置泵1的速度为500
        set_speed('Pump2', speed) # 设置泵2的速度为500
        set_speed('Pump3', speed)  # 设置泵3的速度为500
        stop_pump('Pump4')
        set_speed('Pump5', speed)  # 设置泵5的速度为500
        set_speed('Pump6', speed)  # 设置泵6的速度为500
        stop_pump('Pump7')  # 停止泵7
        set_speed('Pump8', speed)
        set_speed('Pump9', speed)  # 设置泵9的速度为500
        stop_pump('Pump10')  # 停止泵10
        set_speed('Pump11', speed)  # 设置泵11的速度为500
        set_speed('Pump12', speed)

        time.sleep(10)

        canobj = CAN_OBJ()
        canobj.ID = 0x101
        canobj.DataLen = 8
        canobj.data[:] = (0x41, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
        canobj.RemoteFlag = 0
        canobj.ExternFlag = 0
        ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
        ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

        speed = 1500  # 固定速度
        set_speed('Pump1', speed)  # 设置泵1的速度为500
        stop_pump('Pump2')  # 停止泵2
        set_speed('Pump3', speed)  # 设置泵3的速度为500
        set_speed('Pump4', speed)
        stop_pump('Pump5')  # 停止泵5
        set_speed('Pump6', speed)  # 设置泵6的速度为500
        set_speed('Pump7', speed)  # 设置泵7的速度为500
        stop_pump('Pump8')  # 停止泵8
        set_speed('Pump9', speed)  # 设置泵9的速度为500
        set_speed('Pump10', speed)  # 设置泵10的速度为500
        stop_pump('Pump11')  # 停止泵11
        set_speed('Pump12', speed)

        time.sleep(10)

        while (X > 5):
            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x21, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump1', speed)  # 设置泵1的速度为500
            stop_pump('Pump2')  # 停止泵2
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            set_speed('Pump4', speed)
            stop_pump('Pump5')  # 停止泵5
            set_speed('Pump6', speed)  # 设置泵6的速度为500
            set_speed('Pump7', speed)  # 设置泵7的速度为500
            stop_pump('Pump8')  # 停止泵8
            set_speed('Pump9', speed)  # 设置泵9的速度为500
            set_speed('Pump10', speed)  # 设置泵10的速度为500
            stop_pump('Pump11')  # 停止泵11
            set_speed('Pump12', speed)


            time.sleep(10)

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x0A, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            stop_pump('Pump1')  # 停止泵1
            stop_pump('Pump2')  # 停止泵2
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            stop_pump('Pump4')  # 停止泵4
            stop_pump('Pump5')  # 停止泵5
            set_speed('Pump6', speed)  # 设置泵6的速度为500
            stop_pump('Pump7')  # 停止泵7
            stop_pump('Pump8')  # 停止泵8
            set_speed('Pump9', speed)  # 设置泵9的速度为500
            stop_pump('Pump10')  # 停止泵10
            stop_pump('Pump11')  # 停止泵11
            set_speed('Pump12', speed)  # 设置泵12的速度为500


            time.sleep(10)

            canobj = CAN_OBJ()
            canobj.ID = 0x101
            canobj.DataLen = 8
            canobj.data[:] = (0x11, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00)  # 使用切片直接赋值
            canobj.RemoteFlag = 0
            canobj.ExternFlag = 0
            ecan.Tramsmit(USBCAN2, DevIndex, Channel1, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex, Channel2, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel3, canobj)
            ecan.Tramsmit(USBCAN2, DevIndex1, Channel4, canobj)

            speed = 1500  # 固定速度
            set_speed('Pump1', speed)  # 设置泵1的速度为500
            stop_pump('Pump2')  # 停止泵2
            set_speed('Pump3', speed)  # 设置泵3的速度为500
            set_speed('Pump4', speed)
            stop_pump('Pump5')  # 停止泵5
            set_speed('Pump6', speed)  # 设置泵6的速度为500
            set_speed('Pump7', speed)  # 设置泵7的速度为500
            stop_pump('Pump8')  # 停止泵8
            set_speed('Pump9', speed)  # 设置泵9的速度为500
            set_speed('Pump10', speed)  # 设置泵10的速度为500
            stop_pump('Pump11')  # 停止泵11
            set_speed('Pump12', speed)

            time.sleep(10)
            X = X - 1;







lb1 = Label(root, text="CAN1波特率:", bd=3, font=("Arial", 12))
lb1.grid(row=1, column=0, padx=1, pady=1, sticky='w')
lb2 = Label(root, text="CAN2波特率:", bd=3, font=("Arial", 12))
lb2.grid(row=2, column=0, padx=1, pady=1, sticky='w')
lb3 = Label(root, text="CAN3波特率:", bd=3, font=("Arial", 12))
lb3.grid(row=2, column=0, padx=1, pady=1, sticky='w')
lb4 = Label(root, text="CAN4波特率:", bd=3, font=("Arial", 12))
lb4.grid(row=2, column=0, padx=1, pady=1, sticky='w')
lb5 = Label(root, text="CAN5波特率:", bd=3, font=("Arial", 12))
lb5.grid(row=2, column=0, padx=1, pady=1, sticky='w')
lb6 = Label(root, text="CAN5波特率:", bd=3, font=("Arial", 12))
lb6.grid(row=2, column=0, padx=1, pady=1, sticky='w')

lbsn = Label(root, text="SN:", bd=3, font=("Arial", 12), width=30)
lbsn.grid(row=2, column=3, padx=5, pady=5, sticky='w')
tabcontrol = ttk.Notebook(root)
tab1 = ttk.Frame(tabcontrol)
tab2 = ttk.Frame(tabcontrol)
tab3 = ttk.Frame(tabcontrol)
tab4 = ttk.Frame(tabcontrol)
tab5 = ttk.Frame(tabcontrol)
tab6 = ttk.Frame(tabcontrol)
tabcontrol.grid(row=3, columnspan=5, sticky='nw')
tabcontrol.add(tab1, text="CAN1")
tabcontrol.add(tab2, text="CAN2")
tabcontrol.add(tab3, text="CAN3")
tabcontrol.add(tab4, text="CAN4")
tabcontrol.add(tab5, text="CAN5")
tabcontrol.add(tab6, text="CAN6")
# baudvaluecan1 = StringVar()
# baudvaluecan1.set("250k")
# baudvaluecan2 = StringVar()
# baudvaluecan2.set("250k")
# baudvaluecan3 = StringVar()
# baudvaluecan3.set("250k")
# baudvaluecan4 = StringVar()
# baudvaluecan4.set("250k")
# baudvaluecan5 = StringVar()
# baudvaluecan5.set("250k")
# baudvaluecan6 = StringVar()
# baudvaluecan6.set("250k")
# baudvalues = ["1M", "800k", "666k", "500k", "400k", "250k", "200k", "125k", "100k", "80k", "50k"]
# can1com = tkinter.ttk.Combobox(master=root, state="readonly", font=("Arial", 12), textvariable=baudvaluecan1,
#                                values=baudvalues)
# can1com.grid(row=1, column=1, padx=1, pady=1, sticky='nw')
#
# can2com = tkinter.ttk.Combobox(master=root, state="readonly", font=("Arial", 12), textvariable=baudvaluecan2,
#                                values=baudvalues)
# can2com.grid(row=2, column=1, padx=1, pady=1, sticky='w')
#
# can3com = tkinter.ttk.Combobox(master=root, state="readonly", font=("Arial", 12), textvariable=baudvaluecan3,
#                                values=baudvalues)
# can3com.grid(row=2, column=1, padx=1, pady=1, sticky='w')
#
# can4com = tkinter.ttk.Combobox(master=root, state="readonly", font=("Arial", 12), textvariable=baudvaluecan4,
#                                values=baudvalues)
# can4com.grid(row=2, column=1, padx=1, pady=1, sticky='w')
#
# can5com = tkinter.ttk.Combobox(master=root, state="readonly", font=("Arial", 12), textvariable=baudvaluecan5,
#                                values=baudvalues)
# can5com.grid(row=2, column=1, padx=1, pady=1, sticky='w')
#
# can6com = tkinter.ttk.Combobox(master=root, state="readonly", font=("Arial", 12), textvariable=baudvaluecan6,
#                                values=baudvalues)
# can6com.grid(row=2, column=1, padx=1, pady=1, sticky='w')

btopen = Button(root, text="打开设备", command=caninit)
btopen.grid(row=1, column=2, padx=1, pady=1, sticky='w')
btreadinfo = Button(root, text="读取设备信息", command=readmess, state='disabled')
btreadinfo.grid(row=2, column=2, padx=1, pady=1, sticky='w')


# Create frame to hold the controls
frame = ttk.Frame(root, padding="20")
frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
# Create labels and entry boxes for each pump speed
speed_entries = []
for i, pump_name in enumerate(pump_controls):
    ttk.Label(frame, text=pumpnamelist[i]).grid(row=i, column=0, padx=10, pady=5)
    speed_entry = ttk.Entry(frame)
    if pump_name != "Pump5":
        speed_entry.insert(0,"600")
    speed_entry.grid(row=i, column=1, padx=5, pady=5)
    speed_entries.append(speed_entry)
    dir_button = Button(frame, text="left", command=lambda p=pump_name: set_pump_direction(p,"1"))
    dir_button.grid(row=i, column=2, padx=5, pady=5)
    dir2_button = Button(frame, text="right", command=lambda p=pump_name: set_pump_direction(p,"0"))
    dir2_button.grid(row=i, column=3, padx=5, pady=5)


# Create button to set speeds for all pumps
set_speed_button = Button(root, text="Set Speeds", command=set_all_pump_speeds)
set_speed_button.grid(row=1, column=3, padx=2, pady=8)

# Create button to stop all pumps
stop_button = Button(root, text="Stop All Pumps", command=stop_all_pumps)
stop_button.grid(row=1, column=4, padx=2, pady=8)

stopsys_button = Button(root, text="Stop System", command=stop_system)
stopsys_button.grid(row=1, column=5, padx=2, pady=8)

# Create label to display status messages
status_label = Label(root, text="", foreground="green")
status_label.grid(row=9, column=0, columnspan=2, pady=5)


btauto = Button(root, text="AUTO Control", command=sendauto)
btauto.grid(row=2, column=3, padx=1, pady=1, sticky='w')


Step1 = Button(tab2, text="S1", command=S1)
Step1.grid(row=1, column=1, padx=5, pady=5, sticky='w')
Step2 = Button(tab2, text="S2", command=S2)
Step2.grid(row=1, column=2, padx=5, pady=5, sticky='w')
Step3 = Button(tab2, text="S3", command=S3)
Step3.grid(row=1, column=3, padx=5, pady=5, sticky='w')
Step4 = Button(tab2, text="S4", command=S4)
Step4.grid(row=1, column=4, padx=5, pady=5, sticky='w')
Step5 = Button(tab2, text="S5", command=S5)
Step5.grid(row=1, column=5, padx=5, pady=5, sticky='w')

Step6 = Button(root, text="Step6", command=step6)
Step6.grid(row=1, column=8, padx=1, pady=1, sticky='w')

Step01 = Button(root, text="Step01", command=step01)
Step01.grid(row=2, column=5, padx=1, pady=1, sticky='w')

Step02 = Button(root, text="Step02", command=step02)
Step02.grid(row=2, column=6, padx=1, pady=1, sticky='w')

Step03 = Button(root, text="Step03", command=step03)
Step03.grid(row=2, column=7, padx=1, pady=1, sticky='w')

Step04 = Button(root, text="Step04", command=step04)
Step04.grid(row=2, column=8, padx=1, pady=1, sticky='w')

for i in range(24):
    btn = tk.Button(tab1, text=namelist[i], width=10,
                    command=lambda i=i: count(i))
    btn.grid(row=i // 10, column=i % 10, padx=5, pady=5)  # 5 列布局
    buttons.append(btn)
on_button = tk.Button(tab1, text="On", command=turnvalve)
on_button.grid(row=4, column=1, padx=5, pady=5)
onall_button = tk.Button(tab1, text="All_On", command=turn_on_all)
onall_button.grid(row=4, column=2, padx=5, pady=5)
offall_button = tk.Button(tab1, text="All_Off", command=turn_off_all)
offall_button.grid(row=4, column=3, padx=5, pady=5)

for i in range(10):
    btn = tk.Button(tab3, text=i, width=10,
                    command=lambda i=i: valveswitch(i))
    btn.grid(row=i // 5, column=i % 5, padx=5, pady=5)  # 5 列布局
    buttons.append(btn)
pumpin_button = tk.Button(tab3, text="inject_in", command=injct_pump_input)
pumpin_button.grid(row=4, column=2, padx=5, pady=5)
pumpout_button = tk.Button(tab3, text="inject_out", command=injct_pump_output)
pumpout_button.grid(row=4, column=3, padx=5, pady=5)

# lb_ID_CAN1 = Label(tab1, text="ID(Hex)", bd=3, font=("Arial", 12))
# lb_ID_CAN1.grid(row=0, column=0, sticky='w')
# e_ID_CAN1 = Entry(tab1, bd=3, font=("Arial", 12))
# e_ID_CAN1.grid(row=1, column=0, sticky='w')
# e_ID_CAN1.insert(0, "00000101")
# ext_CAN1 = IntVar()
# cb_Ext_CAN1 = Checkbutton(tab1, text="Extended", variable=ext_CAN1, bd=3, font=("Arial", 12))
# cb_Ext_CAN1.grid(row=0, column=1, sticky='w')
# rtr_CAN1 = IntVar()
# cb_Rtr_CAN1 = Checkbutton(tab1, text="RTR", variable=rtr_CAN1, bd=3, font=("Arial", 12))
# cb_Rtr_CAN1.grid(row=1, column=1, sticky='w')
# ct_Length_CAN1 = Control(tab1, label='Length(0-8):', integer=True, max=8, min=0, value=8, step=1)
# ct_Length_CAN1.grid(row=0, column=7, columnspan=4, sticky='w')
# s1 = Scrollbar(tab1, orient=VERTICAL)
# s1.grid(row=2, column=11,sticky='ns')
# listreadcan1 = Listbox(tab1, font=("Arial", 12), height=20, width=90, yscrollcommand=s1.set)
# listreadcan1.grid(row=2, column=0, columnspan=11, sticky='nw')
# s1.config(command=listreadcan1.yview)
# lb_Data_CAN1 = Label(tab1, text="Data(Hex)", bd=3, font=("Arial", 12))
# lb_Data_CAN1.grid(row=0, column=3, columnspan=4, sticky='w')
# Data0_CAN1 = StringVar()
# e_Data0_CAN1 = Entry(tab1, textvariable=Data0_CAN1, width=3, bd=3, font=("Arial", 12))
# e_Data0_CAN1.grid(row=1, column=3, padx=2, pady=1, sticky='w')
# Data0_CAN1.set('00')
# Data1_CAN1 = StringVar()
# e_Data1_CAN1 = Entry(tab1, textvariable=Data1_CAN1, width=3, bd=3, font=("Arial", 12))
# e_Data1_CAN1.grid(row=1, column=4, padx=2, pady=1, sticky='w')
# Data1_CAN1.set('00')
# Data2_CAN1 = StringVar()
# e_Data2_CAN1 = Entry(tab1, textvariable=Data2_CAN1, width=3, bd=3, font=("Arial", 12))
# e_Data2_CAN1.grid(row=1, column=5, padx=2, pady=1, sticky='w')
# Data2_CAN1.set('00')
# Data3_CAN1 = StringVar()
# e_Data3_CAN1 = Entry(tab1, textvariable=Data3_CAN1, width=3, bd=3, font=("Arial", 12))
# e_Data3_CAN1.grid(row=1, column=6, padx=2, pady=1, sticky='w')
# Data3_CAN1.set('00')
# Data4_CAN1 = StringVar()
# e_Data4_CAN1 = Entry(tab1, textvariable=Data4_CAN1, width=3, bd=3, font=("Arial", 12))
# e_Data4_CAN1.grid(row=1, column=7, padx=2, pady=1, sticky='w')
# Data4_CAN1.set('00')
# Data5_CAN1 = StringVar()
# e_Data5_CAN1 = Entry(tab1, textvariable=Data5_CAN1, width=3, bd=3, font=("Arial", 12))
# e_Data5_CAN1.grid(row=1, column=8, padx=2, pady=1, sticky='w')
# Data5_CAN1.set('00')
# Data6_CAN1 = StringVar()
# e_Data6_CAN1 = Entry(tab1, textvariable=Data6_CAN1, width=3, bd=3, font=("Arial", 12))
# e_Data6_CAN1.grid(row=1, column=9, padx=2, pady=1, sticky='w')
# Data6_CAN1.set('00')
# Data7_CAN1 = StringVar()
# e_Data7_CAN1 = Entry(tab1, textvariable=Data7_CAN1, width=3, bd=3, font=("Arial", 12))
# e_Data7_CAN1.grid(row=1, column=10, padx=2, pady=1, sticky='w')
# Data7_CAN1.set('00')
# bt_send_CAN1 = Button(tab1, text='发送数据', state='disabled', font=("Arial", 12), bd=3, command=sendcan1)
# bt_send_CAN1.grid(row=1, column=12, padx=2, pady=1)
# bt_clear_CAN1 = Button(tab1, text='清空', font=("Arial", 12), bd=3, command=clearcan1)
# bt_clear_CAN1.grid(row=2, column=12, padx=2, pady=1)
# send_hex_frame(valve_ser,getcommand("01"))
caninit()
turnvalve()
stop_all_pumps()

# 创建传感器监控框架 - 移动到右上角
sensor_frame = ttk.LabelFrame(root, text="传感器监控", padding="10")
sensor_frame.grid(row=0, column=4, columnspan=3, rowspan=3, padx=10, pady=5, sticky='ne')

# 传感器数据显示标签
ph_value_label = Label(sensor_frame, text="pH: --", font=("Arial", 10), bg="lightblue", width=12)
ph_value_label.grid(row=0, column=0, padx=3, pady=3)

temp_value_label = Label(sensor_frame, text="温度: --°C", font=("Arial", 10), bg="lightblue", width=12)
temp_value_label.grid(row=0, column=1, padx=3, pady=3)

ec_value_label = Label(sensor_frame, text="EC: --", font=("Arial", 10), bg="lightyellow", width=12)
ec_value_label.grid(row=0, column=2, padx=3, pady=3)

# 传感器控制按钮
btn_start_sensor = Button(sensor_frame, text="启动监控", command=start_sensor_monitoring, bg="lightgreen")
btn_start_sensor.grid(row=1, column=0, padx=3, pady=3, sticky='ew')

btn_stop_sensor = Button(sensor_frame, text="停止监控", command=stop_sensor_monitoring, bg="lightcoral",
                         state='disabled')
btn_stop_sensor.grid(row=1, column=1, padx=3, pady=3, sticky='ew')

# 传感器状态标签
sensor_status_label = Label(sensor_frame, text="监控未启动", font=("Arial", 9), fg="gray")
sensor_status_label.grid(row=1, column=2, padx=3, pady=3)







# 在传感器监控框架之后添加泵状态监控框架
pump_monitor_frame = ttk.LabelFrame(root, text="泵状态监控", padding="10")
pump_monitor_frame.grid(row=0, column=3, columnspan=4, padx=10, pady=5, sticky='ew')

# 创建泵状态显示标签
pump_status_labels = []
for i, pump_name in enumerate(pump_controls.keys()):
    status_label = Label(pump_monitor_frame, text=f"{pumpnamelist[i]}: --",
                        font=("Arial", 9), bg="lightgray", width=25, anchor='w')
    row = i // 4  # 每行4个
    col = i % 4
    status_label.grid(row=row, column=col, padx=2, pady=2, sticky='ew')
    pump_status_labels.append(status_label)

# 泵状态监控控制按钮
control_frame = ttk.Frame(pump_monitor_frame)
control_frame.grid(row=3, column=0, columnspan=4, pady=5)

btn_start_pump_monitor = Button(control_frame, text="启动泵监控", command=start_pump_status_monitoring_optimized,
                               bg="lightgreen")
btn_start_pump_monitor.grid(row=0, column=0, padx=5, pady=3)

btn_stop_pump_monitor = Button(control_frame, text="停止泵监控", command=stop_pump_status_monitoring_optimized,
                              bg="lightcoral", state='disabled')
btn_stop_pump_monitor.grid(row=0, column=1, padx=5, pady=3)

# 泵监控状态标签
pump_monitor_status_label = Label(control_frame, text="泵监控未启动", font=("Arial", 9), fg="gray")
pump_monitor_status_label.grid(row=0, column=2, padx=5, pady=3)







# 5. 修改程序关闭函数，确保正确释放资源
def on_closing():
    """程序关闭时的清理工作"""
    stop_sensor_monitoring()
    stop_pump_status_monitoring_optimized()

    # 关闭所有串口连接
    try:
        for pump_name in pump_controls:
            if pump_controls[pump_name]['serial'].is_open:
                pump_controls[pump_name]['serial'].close()
                print(f"已关闭 {pump_name} 串口")
    except:
        pass

    try:
        if valve_ser and valve_ser.is_open:
            valve_ser.close()
            print("已关闭阀门控制串口")
    except:
        pass

    try:
        # 如果PHEC_ser存在且打开，关闭它
        if 'PHEC_ser' in globals() and PHEC_ser and PHEC_ser.is_open:
            PHEC_ser.close()
            print("已关闭PHEC串口")
    except:
        pass

    root.destroy()


# 绑定窗口关闭事件
root.protocol("WM_DELETE_WINDOW", on_closing)





root.mainloop()
