# -*- coding: utf-8 -*-
from pydantic import BaseModel, Field

class PumpSpeedRequest(BaseModel):
    pump_name: str
    speed: int = Field(..., ge=0, le=1023)

class PumpDirectionRequest(BaseModel):
    pump_name: str
    direction: str = Field(..., pattern="^[01]$") # "0" for Reverse, "1" for Forward

class PumpNameRequest(BaseModel):
    pump_name: str