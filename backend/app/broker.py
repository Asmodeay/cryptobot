from __future__ import annotations
import ccxt  # noqa: F401
import time
from dataclasses import dataclass
from typing import Dict, Optional
from datetime import datetime, timezone
from .config import CFG
from .types import Order, OrderStatus, Side

@dataclass
class PaperState:
    balance_usd: float
    positions: Dict[str, float]  # symbol -> qty

class PaperBroker:
    """Keeps fills simple: executes at provided price; symbol quoted in USDT."""
    def __init__(self, start_balance: float):
        self.state = PaperState(balance_usd=start_balance, positions={})

    def _quote_ccy(self, symbol:str) -> str:
        return symbol.split("/")[-1]

    def place_order(self, symbol:str, side:Side, qty:float, price:float) -> Order:
        cost = qty * price
        if side == Side.BUY and self.state.balance_usd < cost:
            return Order(symbol=symbol, side=side, qty=qty, price=price, status=OrderStatus.REJECTED,
                         created_at=datetime.now(timezone.utc), mode="PAPER")
        # immediate fill model
        if side == Side.BUY:
            self.state.balance_usd -= cost
            self.state.positions[symbol] = self.state.positions.get(symbol,0) + qty
        else:
            pos = self.state.positions.get(symbol,0)
            qty_to_sell = min(pos, qty)
            self.state.positions[symbol] = pos - qty_to_sell
            self.state.balance_usd += qty_to_sell * price
        return Order(symbol=symbol, side=side, qty=qty, price=price, status=OrderStatus.FILLED,
                     created_at=datetime.now(timezone.utc), filled_at=datetime.now(timezone.utc), mode="PAPER")

class CcxtExchange:
    """Thin wrapper; live trading only when MODE=REAL and keys exist."""
    def __init__(self, exchange_id:str, key:str|None, secret:str|None):
        ex = getattr(ccxt, exchange_id)()
        if key and secret:
            ex.apiKey = key
            ex.secret = secret
            ex.options = {"defaultType":"future"}
        self.ex = ex

    def candles(self, symbol:str, timeframe:str, limit:int=200):
        ohlcv = self.ex.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        return [{"ts":x[0],"open":x[1],"high":x[2],"low":x[3],"close":x[4],"volume":x[5]} for x in ohlcv]

    def market_price(self, symbol:str) -> float:
        t = self.ex.fetch_ticker(symbol)
        return float(t["last"])

    def place_order(self, symbol:str, side:Side, qty:float, price:float) -> Order:
        # Market order for simplicity
        order_side = "buy" if side==Side.BUY else "sell"
        o = self.ex.create_order(symbol, type="market", side=order_side, amount=qty)
        now = datetime.now(timezone.utc)
        return Order(symbol=symbol, side=side, qty=qty, price=price, status=OrderStatus.FILLED,
                     created_at=now, filled_at=now, mode="REAL")