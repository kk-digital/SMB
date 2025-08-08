# -*- coding: utf-8 -*-

# --- 泵配置 ---
# 严格保持您原始文件中的配置
pump_controls = {
    'Pump1': {'serial': None, 'speed': 0, 'port': 'COM8'},
    'Pump2': {'serial': None, 'speed': 0, 'port': 'COM11'},
    'Pump3': {'serial': None, 'speed': 0, 'port': 'COM13'},
    'Pump4': {'serial': None, 'speed': 0, 'port': 'COM17'},
    'Pump5': {'serial': None, 'speed': 0, 'port': 'COM18'},
    'Pump6': {'serial': None, 'speed': 0, 'port': 'COM15'},
    'Pump7': {'serial': None, 'speed': 0, 'port': 'COM10'},
    'Pump8': {'serial': None, 'speed': 0, 'port': 'COM7'},
    'Pump9': {'serial': None, 'speed': 0, 'port': 'COM5'},
    'Pump10': {'serial': None, 'speed': 0, 'port': 'COM16'},
    'Pump11': {'serial': None, 'speed': 0, 'port': 'COM9'},
}

# 泵状态存储字典
pump_status = {name: {'running': False, 'direction': 'CW', 'speed': 0, 'online': False} for name in
               pump_controls.keys()}

# 泵状态后台监控任务的运行标志
_is_status_querying: bool = False