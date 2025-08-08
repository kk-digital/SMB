# -*- coding: utf-8 -*-
import serial
import logging
import asyncio
import json
import time # 确保 time 模块已导入
from concurrent.futures import ThreadPoolExecutor

from service_pump_storage import state

# sio实例将由 orchestration_server/main.py 在启动时注入
sio = None


def init_pump_serials():
    for name, config in state.pump_controls.items():
        try:
            config['serial'] = serial.Serial(config['port'], 115200, timeout=1)
            logging.info(f"Successfully connected {name} to {config['port']}")
        except Exception as e:
            logging.error(f"Failed to connect {name} to {config['port']}: {e}")
            config['serial'] = None


def close_pump_serials():
    for config in state.pump_controls.values():
        if config['serial'] and config['serial'].is_open:
            config['serial'].close()


def set_pump_direction(pname: str, direction: str) -> bool:
    """设置泵方向，并返回操作是否成功"""
    pump = state.pump_controls.get(pname)
    if not (pump and pump.get('serial')):
        logging.warning(f"Pump {pname} not initialized.")
        return False
    try:
        cmd = b'C\n' if direction == "1" else b'R\n'
        pump['serial'].write(cmd)
        return True
    except Exception as e:
        logging.error(f"Error setting pump direction for {pname}: {e}")
        return False


def set_speed(pump_name: str, speed: int) -> bool:
    """设置泵转速，并返回操作是否成功"""
    pump = state.pump_controls.get(pump_name)
    if not (pump and pump.get('serial')):
        logging.warning(f"Pump {pump_name} not initialized.")
        return False
    try:
        speed_val = max(0, min(1023, int(speed)))
        pump['serial'].write(b'S\n')
        command = f'V{speed_val}\n'.encode()
        pump['serial'].write(command)
        pump['speed'] = speed_val
        return True
    except Exception as e:
        logging.error(f"Error setting speed for {pump_name}: {e}")
        return False


def stop_pump(pump_name: str) -> bool:
    """停止单个泵，并返回操作是否成功"""
    pump = state.pump_controls.get(pump_name)
    if not (pump and pump.get('serial')):
        logging.warning(f"Pump {pump_name} not initialized.")
        return False
    try:
        pump['serial'].write(b'T\n')
        return True
    except Exception as e:
        logging.error(f"Failed to stop {pump_name}: {e}")
        return False


def start_pump(pump_name: str) -> bool:
    """启动单个泵，并返回操作是否成功"""
    pump = state.pump_controls.get(pump_name)
    if not (pump and pump.get('serial')):
        logging.warning(f"Pump {pump_name} not initialized.")
        return False
    try:
        pump['serial'].write(b'A\n')
        return True
    except Exception as e:
        logging.error(f"Failed to start {pump_name}: {e}")
        return False


def stop_all_pumps() -> bool:
    """停止所有泵，这是一个尽力而为的操作"""
    results = [stop_pump(pump_name) for pump_name in state.pump_controls]
    logging.info("All pumps stop command sent.")
    return any(results)


# --- 状态查询和后台任务逻辑 ---
def get_pump_status():
    return state.pump_status


def is_pump_monitoring():
    return state._is_status_quering


def start_monitoring():
    state._is_status_quering = True


def stop_monitoring():
    state._is_status_quering = False


def _query_single_pump_status_sync(pump_name: str):
    """(同步阻塞) 查询单个泵状态的函数，将在线程池中运行"""
    ser = state.pump_controls[pump_name].get('serial')
    if not ser:
        state.pump_status[pump_name]['online'] = False
        return

    try:
        ser.reset_input_buffer()
        ser.write(b'Q\n')

        # --- 关键修正 ---
        # 恢复到原始、健壮的读取方式：在read_until中指定超时
        response = ser.read_until(b'\n', timeout=0.05).decode('utf-8', errors='ignore')

        if response and "STATUS:" in response:
            status_data = json.loads(response.split("STATUS:")[1])
            state.pump_status[pump_name].update({
                'running': status_data.get('running', False),
                'direction': status_data.get('direction', 'CW'),
                'speed': status_data.get('speed', 0),
                'online': True
            })
        else:
            state.pump_status[pump_name]['online'] = False
    except (serial.SerialException, json.JSONDecodeError, KeyError, TypeError, AttributeError) as e:
        state.pump_status[pump_name]['online'] = False


async def query_all_pumps_status_parallel():
    """(异步) 后台任务循环，使用线程池并行查询所有泵的状态"""
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(max_workers=len(state.pump_controls)) as executor:
        while state._is_status_quering:
            try:
                tasks = [loop.run_in_executor(executor, _query_single_pump_status_sync, name) for name in
                         state.pump_controls.keys()]
                await asyncio.gather(*tasks)

                if sio:
                    await sio.emit('pump_status', state.pump_status)

                await asyncio.sleep(0.2)
            except asyncio.CancelledError:
                logging.info("Pump status query task was cancelled.")
                break
            except Exception as e:
                logging.error(f"Pump query loop error: {e}")
                await asyncio.sleep(1)