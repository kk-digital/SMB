# -*- coding: utf-8 -*-
import logging
import serial
import numpy as np

from service_valve_storage import state
from service_can_storage import state as can_state
from service_pump_client import client as pump_client
from shared_hardware import ecan
from maniv import getcommand, send_hex_frame


def is_can_open():
    return can_state.musbcanopen


def get_selected_valves():
    return state.selected_btn


def init_valve_serial():
    try:
        state.valve_ser = serial.Serial(state.VALVE_SWITCH_PORT, baudrate=9600, timeout=1)
        logging.info(f"Successfully connected valve switcher to {state.VALVE_SWITCH_PORT}")
    except Exception as e:
        logging.error(f"Failed to connect valve switcher: {e}")
        state.valve_ser = None


def close_valve_serial():
    if state.valve_ser and state.valve_ser.is_open:
        state.valve_ser.close()


def count(k: int):
    i = state.realist[k] // 5
    j = state.realist[k] % 5
    if state.statematrix[i][j] == 0:
        state.statematrix[i][j] = 1
        state.selected_btn.add(k)
    else:
        state.statematrix[i][j] = 0
        state.selected_btn.discard(k)


def turn_valve() -> bool:
    return ecan.turnvalve()


def turn_on_all_valves() -> bool:
    return ecan.turn_on_all()


def turn_off_all_valves() -> bool:
    return ecan.turn_off_all()


def valveswitch(target_pole: int) -> bool:
    mani = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "0A"]
    if state.valve_ser and (0 < target_pole <= len(mani)):
        try:
            command = getcommand(mani[target_pole - 1])
            send_hex_frame(state.valve_ser, command)
            logging.info(f"Switched valve to pole {target_pole}")
            return True
        except Exception as e:
            logging.error(f"Failed to switch valve: {e}")
            return False
    logging.warning(f"Valve switcher not connected or invalid pole.")
    return False


def injct_pump_input() -> bool:
    """注射泵吸液逻辑，返回操作是否成功"""
    if not can_state.musbcanopen:
        logging.error("Inject pump input failed: CAN device not open.")
        return False

    # 复合操作，每一步都需要成功
    step1_ok = ecan.updatecan(ecan.DevIndex2, ecan.Channel5, 4)
    step2_ok = pump_client.set_pump_direction("Pump5", "0")
    step3_ok = pump_client.start_pump("Pump5")

    success = step1_ok and step2_ok and step3_ok
    if success:
        logging.info("Inject pump input sequence initiated successfully.")
    else:
        logging.error("Inject pump input sequence failed at some step.")
    return success


def injct_pump_output() -> bool:
    """注射泵排液逻辑，返回操作是否成功"""
    if not can_state.musbcanopen:
        logging.error("Inject pump output failed: CAN device not open.")
        return False

    step1_ok = ecan.updatecan(ecan.DevIndex2, ecan.Channel5, 8)
    step2_ok = pump_client.set_pump_direction("Pump5", "1")
    step3_ok = pump_client.start_pump("Pump5")

    success = step1_ok and step2_ok and step3_ok
    if success:
        logging.info("Inject pump output sequence initiated successfully.")
    else:
        logging.error("Inject pump output sequence failed at some step.")
    return success


def stop_system() -> bool:
    """停止所有泵和阀门"""
    res1 = pump_client.stop_all_pumps()
    res2 = turn_off_all_valves()
    logging.info("System fully stopped command sent.")
    return res1 and res2