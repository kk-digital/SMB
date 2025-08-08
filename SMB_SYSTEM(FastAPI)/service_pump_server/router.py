# -*- coding: utf-8 -*-
from fastapi import APIRouter
from .models import PumpSpeedRequest, PumpDirectionRequest, PumpNameRequest
from service_pump_client import client as pump_client
from orchestration_server.background_tasks import start_monitoring_tasks, stop_monitoring_tasks

router = APIRouter()

@router.post('/pump/set_speed')
async def api_set_pump_speed(data: PumpSpeedRequest):
    success = pump_client.set_speed(data.pump_name, data.speed)
    return {'success': success}

@router.post('/pump/set_direction')
async def api_set_pump_direction(data: PumpDirectionRequest):
    success = pump_client.set_pump_direction(data.pump_name, data.direction)
    return {'success': success}

@router.post('/pump/stop_all')
async def api_stop_all_pumps():
    success = pump_client.stop_all_pumps()
    return {'success': success}

@router.post('/pump/stop')
async def api_stop_pump(data: PumpNameRequest):
    success = pump_client.stop_pump(data.pump_name)
    return {'success': success}

# 监控任务的启停API保持不变，因为它们不直接操作硬件
@router.post('/pump_monitor/start')
async def api_start_pump_monitor():
    if not pump_client.is_pump_monitoring():
        pump_client.start_monitoring()
        await start_monitoring_tasks()
    return {'success': True}

@router.post('/pump_monitor/stop')
async def api_stop_pump_monitor():
    if pump_client.is_pump_monitoring():
        await stop_monitoring_tasks()
    return {'success': True}