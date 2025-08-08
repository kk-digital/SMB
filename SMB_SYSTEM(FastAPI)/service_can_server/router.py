# -*- coding: utf-8 -*-
from fastapi import APIRouter
from service_can_storage import state as can_state
from shared_hardware import ecan

router = APIRouter()

@router.post('/init_can')
async def api_init_can():
    """初始化并启动CAN设备"""
    success = ecan.caninit()
    return {'success': success, 'can_open': can_state.musbcanopen}

@router.post('/close_can')
async def api_close_can():
    """关闭CAN设备"""
    success = ecan.canclose()
    return {'success': success, 'can_open': can_state.musbcanopen}