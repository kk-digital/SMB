# -*- coding: utf-8 -*-
import serial

SENSOR_PORT = 'COM14'
SENSOR_BAUDRATE = 9600
SENSOR_TIMEOUT = 1

sensor_ser: serial.Serial = None
sensor_values = {"pH": 0.0, "temperature": 0.0, "EC": 0.0}
_is_sensor_running: bool = False