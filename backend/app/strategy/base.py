from abc import ABC, abstractmethod
from typing import Sequence
from .types import Candle, Signal, SignalKind, Side
from datetime import datetime, timezone

class Strategy(ABC):
    name: str = "base"

    @abstractmethod
    def generate(self, symbol:str, timeframe:str, candles: Sequence[Candle]) -> Signal: ...