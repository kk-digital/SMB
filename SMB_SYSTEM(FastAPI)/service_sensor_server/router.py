# -*- coding: utf-8 -*-
from fastapi import APIRouter
from service_sensor_client import client as sensor_client
# 从新的 background_tasks 文件导入
from orchestration_server.background_tasks import start_monitoring_tasks, stop_monitoring_tasks

router = APIRouter()

@router.post('/sensor/start')
async def api_start_sensor():
    if not sensor_client.is_sensor_running():
        sensor_client.start_monitoring()
        await start_monitoring_tasks()
    return {'success': True}

@router.post('/sensor/stop')
async def api_stop_sensor():
    if sensor_client.is_sensor_running():
        # 这里只需要调用停止函数，它会处理所有任务
        await stop_monitoring_tasks()
    return {'success': True}