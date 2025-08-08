# -*- coding: utf-8 -*-
import serial
import logging
import asyncio
import time

from service_sensor_storage import state

sio = None


def open_sensor_serial():
    try:
        if state.sensor_ser and state.sensor_ser.is_open:
            state.sensor_ser.close()
        state.sensor_ser = serial.Serial(state.SENSOR_PORT, state.SENSOR_BAUDRATE, timeout=state.SENSOR_TIMEOUT)
        logging.info(f"Sensor serial port {state.SENSOR_PORT} opened.")
        return True
    except serial.SerialException as e:
        logging.error(f"Failed to open sensor serial port: {e}")
        return False


def close_sensor_serial():
    if state.sensor_ser and state.sensor_ser.is_open:
        state.sensor_ser.close()
        state.sensor_ser = None
        logging.info("Sensor serial port closed.")


def send_sensor_hex_frame(hex_string: str):
    if state.sensor_ser and state.sensor_ser.is_open:
        try:
            byte_data = bytes.fromhex(hex_string.replace(" ", ""))
            state.sensor_ser.write(byte_data)
            return True
        except Exception as e:
            logging.error(f"Error sending sensor command: {e}")
    return False


def receive_sensor_data():
    if state.sensor_ser and state.sensor_ser.is_open and state.sensor_ser.in_waiting > 0:
        try:
            data = state.sensor_ser.read(state.sensor_ser.in_waiting)
            return data.hex().upper()
        except Exception as e:
            logging.error(f"Error receiving sensor data: {e}")
    return None


def is_sensor_running():
    return state._is_sensor_running


def start_monitoring():
    state._is_sensor_running = True


def stop_monitoring():
    state._is_sensor_running = False


def get_sensor_values():
    return state.sensor_values


async def query_sensor_data_loop():
    """后台任务循环，用于查询传感器数据"""
    if not open_sensor_serial():
        logging.error("Cannot start sensor monitoring, serial port failed to open.")
        state._is_sensor_running = False
        return

    while state._is_sensor_running:
        try:
            # 在独立的线程中执行同步IO操作
            await asyncio.to_thread(_query_and_update_sensor_sync)
            if sio:
                await sio.emit('sensor_data', state.sensor_values)
        except asyncio.CancelledError:
            logging.info("Sensor query task was cancelled.")
            break
        except Exception as e:
            logging.error(f"Sensor query loop error: {e}")
        finally:
            await asyncio.sleep(1)  # 每隔1秒查询一次

    close_sensor_serial()


def _query_and_update_sensor_sync():
    """(同步阻塞) 实际执行传感器读写的函数"""
    command = "01 03 00 00 00 05 85 C9"
    if send_sensor_hex_frame(command):
        time.sleep(0.2)
        response = receive_sensor_data()
        if response and len(response) >= 20:
            state.sensor_values["pH"] = int(response[6:10], 16) / 100.0
            state.sensor_values["temperature"] = int(response[10:14], 16) / 10.0
            state.sensor_values["EC"] = int(response[14:18], 16)