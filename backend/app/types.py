from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field
from typing import Literal, Optional, List
from datetime import datetime

class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class SignalKind(str, Enum):
    ENTRY = "ENTRY"
    EXIT = "EXIT"
    HOLD = "HOLD"

class Signal(BaseModel):
    symbol: str
    timeframe: str
    side: Optional[Side] = None
    kind: SignalKind = SignalKind.HOLD
    confidence: float = 0.0
    price: float
    generated_at: datetime

class OrderStatus(str, Enum):
    NEW = "NEW"
    FILLED = "FILLED"
    CANCELED = "CANCELED"
    REJECTED = "REJECTED"

class Order(BaseModel):
    id: Optional[int] = None
    symbol: str
    side: Side
    qty: float
    price: float
    status: OrderStatus = OrderStatus.NEW
    created_at: datetime
    filled_at: Optional[datetime] = None
    mode: Literal["PAPER","REAL"] = "PAPER"

class Position(BaseModel):
    symbol: str
    qty: float
    avg_price: float
    unrealized_pnl: float
    realized_pnl: float

class Candle(BaseModel):
    ts: int  # ms
    open: float
    high: float
    low: float
    close: float
    volume: float