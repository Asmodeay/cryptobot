from typing import Sequence
from datetime import datetime, timezone
from .base import Strategy
from ..types import Candle, Signal, SignalKind, Side, Signal
from ..indicators import ema, rsi

class EmaCrossRsi(Strategy):
    name = "ema_cross_rsi"

    def __init__(self, fast:int=9, slow:int=21, rsi_floor:int=45, rsi_ceiling:int=55):
        self.fast=fast; self.slow=slow
        self.rsi_floor=rsi_floor; self.rsi_ceiling=rsi_ceiling

    def generate(self, symbol:str, timeframe:str, candles: Sequence[Candle]) -> Signal:
        closes = [c.close for c in candles]
        if len(closes) < max(self.fast, self.slow)+5:
            return Signal(symbol=symbol, timeframe=timeframe, kind=SignalKind.HOLD, price=closes[-1], generated_at=datetime.now(timezone.utc))
        f = ema(closes, self.fast)
        s = ema(closes, self.slow)
        r = rsi(closes, 14)
        price = closes[-1]
        cross_up = f[-2] <= s[-2] and f[-1] > s[-1]
        cross_dn = f[-2] >= s[-2] and f[-1] < s[-1]
        if cross_up and r[-1] > self.rsi_ceiling:
            return Signal(symbol=symbol, timeframe=timeframe, side=Side.BUY, kind=SignalKind.ENTRY, confidence=0.7, price=price, generated_at=datetime.now(timezone.utc))
        if cross_dn and r[-1] < self.rsi_floor:
            return Signal(symbol=symbol, timeframe=timeframe, side=Side.SELL, kind=SignalKind.ENTRY, confidence=0.7, price=price, generated_at=datetime.now(timezone.utc))
        return Signal(symbol=symbol, timeframe=timeframe, kind=SignalKind.HOLD, price=price, generated_at=datetime.now(timezone.utc))
