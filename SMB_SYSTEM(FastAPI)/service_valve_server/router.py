# -*- coding: utf-8 -*-
from fastapi import APIRouter
from .models import ValveToggleRequest, ValveSwitchRequest
from service_valve_client import client as valve_client

router = APIRouter()

@router.post('/valve/toggle')
async def api_toggle_valve(data: ValveToggleRequest):
    # toggle操作本身不与硬件通信，总是成功的
    valve_client.count(data.valve_id)
    return {'success': True, 'selected': list(valve_client.get_selected_valves())}

@router.post('/valve/turn')
async def api_turn_valve():
    success = valve_client.turn_valve()
    return {'success': success}

@router.post('/valve/turn_on_all')
async def api_turn_on_all():
    success = valve_client.turn_on_all_valves()
    return {'success': success}

@router.post('/valve/turn_off_all')
async def api_turn_off_all():
    success = valve_client.turn_off_all_valves()
    return {'success': success}

@router.post('/valve/switch')
async def api_valve_switch(data: ValveSwitchRequest):
    success = valve_client.valveswitch(data.target_pole)
    return {'success': success}

@router.post('/inject_pump/input')
async def api_inject_pump_input():
    success = valve_client.injct_pump_input()
    return {'success': success}

@router.post('/inject_pump/output')
async def api_inject_pump_output():
    success = valve_client.injct_pump_output()
    return {'success': success}