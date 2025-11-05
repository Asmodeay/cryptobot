import asyncio
from datetime import datetime, timezone, date
from typing import Callable, Sequence
from .config import CFG
from .types import Candle, Side, SignalKind
from .strategy.ema_cross import EmaCrossRsi
from .store import Store
from .broker import PaperBroker, CcxtExchange
from .risk import RiskManager

class Trader:
    def __init__(self, store:Store, broadcast:Callable[[dict],None]):
        self.store = store
        self.broadcast = broadcast
        self.strategy = EmaCrossRsi()
        self.mode = CFG.mode
        self.paper = PaperBroker(CFG.paper_start_balance)
        self.exchange = CcxtExchange(CFG.exchange_id, CFG.api_key, CFG.api_secret)
        self.equity = CFG.paper_start_balance
        self.running = False

    async def _fetch_candles(self, symbol:str, timeframe:str, limit:int=200) -> list[Candle]:
        raw = self.exchange.candles(symbol, timeframe, limit) if self.mode=="REAL" else await self._fake_feed(symbol, timeframe, limit)
        return [Candle(**r) for r in raw]

    async def _fake_feed(self, symbol:str, timeframe:str, limit:int):
        # Simple random walk for demo
        import random
        price = 30000.0
        arr=[]
        for i in range(limit):
            ch = random.uniform(-50,50)
            price = max(100, price+ch)
            arr.append({"ts": i*60000, "open":price-5, "high":price+25, "low":price-25, "close":price, "volume": random.uniform(1,10)})
        return arr

    async def start(self):
        self.running = True
        risk = RiskManager(CFG.risk_fraction, CFG.max_daily_loss_pct, self.equity)
        while self.running:
            for symbol in CFG.symbols:
                candles = await self._fetch_candles(symbol, CFG.timeframe, 200)
                sig = self.strategy.generate(symbol, CFG.timeframe, candles)
                self.store.insert_signal(sig.model_dump())
                self.broadcast({"type":"signal", "data":sig.model_dump()})
                if sig.kind == SignalKind.ENTRY and risk.can_trade(self.equity, date.today()):
                    qty = max(0.0001, round(risk.position_size(self.equity, sig.price), 6))
                    order = (self.paper.place_order(symbol, sig.side, qty, sig.price)
                             if self.mode=="PAPER" else
                             self.exchange.place_order(symbol, sig.side, qty, sig.price))
                    oid = self.store.insert_order(order.model_dump())
                    self.broadcast({"type":"order", "data":{**order.model_dump(), "id": oid}})
                    # naive equity update
                    self.equity += (qty * (1 if order.side==Side.SELL else -1)) * sig.price * 0.0005  # fees impact proxy
                    self.broadcast({"type":"equity", "data":{"ts": int(datetime.now(timezone.utc).timestamp()*1000), "equity": self.equity}})
            await asyncio.sleep(2)

    def stop(self):
        self.running = False