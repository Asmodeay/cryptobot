import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from .store import Store
from .config import CFG
from .trader import Trader

app = FastAPI(title="CryptoBot")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
store = Store(CFG.db_path)
clients:set[WebSocket] = set()

def broadcast(msg:dict):
    dead=[]
    for ws in clients:
        try:
            asyncio.create_task(ws.send_json(msg))
        except Exception:
            dead.append(ws)
    for d in dead:
        clients.discard(d)

trader = Trader(store, broadcast)

@app.get("/api/exchange_info")
def exchange_info():
    info = {"id": CFG.exchange_id, "mode": CFG.mode, "symbols": CFG.symbols}
    try:
        markets = trader.exchange.ex.load_markets()
        info["markets_loaded"] = True
        info["sample_pairs"] = list(markets.keys())[:10]
        info["has_ohlcv"] = bool(getattr(trader.exchange.ex, "has", {}).get("fetchOHLCV", False))
    except Exception as e:
        info["markets_loaded"] = False
        info["error"] = str(e)
    return info

@app.get("/api/status")
def status():
    return {"mode": CFG.mode, "symbols": CFG.symbols, "timeframe": CFG.timeframe, "running": trader.running}

@app.get("/api/recent/{table}")
def recent(table:str):
    assert table in {"signals","orders","trades"}
    return store.recent(table, 200)

@app.post("/api/start")
async def start():
    if trader.running: return {"ok": True, "msg":"already running"}
    asyncio.create_task(trader.start())
    return {"ok": True}

@app.post("/api/stop")
def stop():
    trader.stop()
    return {"ok": True}

@app.websocket("/ws")
async def ws(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    try:
        while True:
            _ = await ws.receive_text()  # keepalive
    except WebSocketDisconnect:
        clients.discard(ws)