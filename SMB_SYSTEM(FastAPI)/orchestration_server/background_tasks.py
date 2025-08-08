# -*- coding: utf-8 -*-
import asyncio
import logging

# 导入client层，因为业务逻辑在client中
from service_sensor_client import client as sensor_client
from service_pump_client import client as pump_client

# 全局变量来持有后台任务，以便可以优雅地取消它们
sensor_task = None
pump_task = None


async def start_monitoring_tasks():
    """根据client中的状态标志，启动所有后台监控任务"""
    global sensor_task, pump_task

    # 检查传感器任务
    if sensor_client.is_sensor_running() and (sensor_task is None or sensor_task.done()):
        logging.info("Starting sensor monitoring background task.")
        # 从client中获取要执行的循环任务
        sensor_task = asyncio.create_task(sensor_client.query_sensor_data_loop())

    # 检查泵任务
    if pump_client.is_pump_monitoring() and (pump_task is None or pump_task.done()):
        logging.info("Starting pump status monitoring background task.")
        # 从client中获取要执行的循环任务
        pump_task = asyncio.create_task(pump_client.query_all_pumps_status_parallel())


async def stop_monitoring_tasks():
    """优雅地停止所有后台任务"""
    global sensor_task, pump_task

    # 停止传感器任务
    if sensor_task and not sensor_task.done():
        logging.info("Stopping sensor monitoring task.")
        sensor_client.stop_monitoring()  # 先设置标志位
        await asyncio.sleep(0.1)  # 给予循环退出的时间
        sensor_task.cancel()
        try:
            await sensor_task
        except asyncio.CancelledError:
            logging.info("Sensor task cancelled successfully.")
        sensor_task = None

    # 停止泵任务
    if pump_task and not pump_task.done():
        logging.info("Stopping pump monitoring task.")
        pump_client.stop_monitoring()  # 先设置标志位
        await asyncio.sleep(0.1)  # 给予循环退出的时间
        pump_task.cancel()
        try:
            await pump_task
        except asyncio.CancelledError:
            logging.info("Pump task cancelled successfully.")
        pump_task = None