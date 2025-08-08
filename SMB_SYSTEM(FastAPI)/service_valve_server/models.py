# -*- coding: utf-8 -*-
from pydantic import BaseModel

class ValveToggleRequest(BaseModel):
    valve_id: int

class ValveSwitchRequest(BaseModel):
    target_pole: int