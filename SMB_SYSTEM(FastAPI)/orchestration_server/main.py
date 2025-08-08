# -*- coding: utf-8 -*-
import asyncio
import logging
import os
from contextlib import asynccontextmanager

import socketio
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse

# 导入所有模块的 "client" (业务逻辑层) 和 "server" (路由层)
from service_can_server import router as can_router
from service_pump_client import client as pump_client
from service_pump_server import router as pump_router
from service_sensor_client import client as sensor_client
from service_sensor_server import router as sensor_router
from service_valve_client import client as valve_client
from service_valve_server import router as valve_router
from shared_hardware.ecan import canclose

# 从新文件中导入后台任务管理器
from .background_tasks import stop_monitoring_tasks

# ------------------- 日志配置 -------------------
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# ------------------- 应用生命周期管理 (Lifespan) -------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- 应用启动时 ---
    logging.info("Application starting up...")
    # 移除 pump_client.init_pump_serials()，因为现在是按需连接
    valve_client.init_valve_serial() # 保留阀门切换器的初始化

    # 注入sio实例到需要它的模块
    pump_client.sio = sio
    sensor_client.sio = sio

    yield  # 在此暂停，等待应用运行

    # --- 应用关闭时 ---
    logging.info("Application shutting down...")
    await stop_monitoring_tasks()  # 调用从新文件导入的函数
    logging.info("Cleaning up resources...")
    valve_client.stop_system()
    # 移除 pump_client.close_pump_serials()
    sensor_client.close_sensor_serial()
    valve_client.close_valve_serial()
    canclose()
    logging.info("Cleanup finished.")


# ------------------- FastAPI 与 Socket.IO 实例 -------------------
app = FastAPI(lifespan=lifespan)
sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins="*")
socket_app = socketio.ASGIApp(sio)

# 挂载Socket.IO应用
app.mount("/socket.io/", socket_app)

# ------------------- 注册所有模块的API路由 -------------------
app.include_router(can_router.router, prefix="/api", tags=["CAN Service"])
app.include_router(pump_router.router, prefix="/api", tags=["Pump Service"])
app.include_router(valve_router.router, prefix="/api", tags=["Valve Service"])
app.include_router(sensor_router.router, prefix="/api", tags=["Sensor Service"])


# ------------------- 系统级复合API -------------------
@app.post('/api/system/stop', tags=["System"])
async def api_system_stop():
    """停止整个系统：关闭所有泵和阀门"""
    valve_client.stop_system()
    return {'success': True}


@app.get('/api/status', tags=["System"])
async def api_get_status():
    """获取系统当前所有状态的快照"""
    return {
        'can_open': valve_client.is_can_open(),
        'sensor_running': sensor_client.is_sensor_running(),
        'pump_monitor_running': pump_client.is_pump_monitoring(),
        'sensor_values': sensor_client.get_sensor_values(),
        'pump_status': pump_client.get_pump_status(),
        'selected_valves': list(valve_client.get_selected_valves())
    }


# ------------------- WebSocket 事件处理 -------------------
@sio.event
async def connect(sid, environ):
    logging.info(f"Client connected: {sid}")
    await sio.emit('status_update', {
        'can_open': valve_client.is_can_open(),
        'sensor_running': sensor_client.is_sensor_running(),
        'pump_monitor_running': pump_client.is_pump_monitoring(),
    }, to=sid)


@sio.event
async def disconnect(sid):
    logging.info(f"Client disconnected: {sid}")


# ------------------- 静态文件服务 -------------------
@app.get("/", include_in_schema=False)
async def read_root(request: Request):
    html_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'html_V6_without_auto.html')
    return FileResponse(html_file_path)