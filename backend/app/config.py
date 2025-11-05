import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv(override=True)

@dataclass
class Config:
    mode: str = os.getenv("MODE","PAPER").upper()
    exchange_id: str = os.getenv("EXCHANGE_ID","binance")
    api_key: str | None = os.getenv("API_KEY") or None
    api_secret: str | None = os.getenv("API_SECRET") or None
    symbols: list[str] = tuple(s.strip() for s in os.getenv("SYMBOLS","BTC/USDT").split(",") if s.strip())
    timeframe: str = os.getenv("TIMEFRAME","1m")
    db_path: str = os.getenv("DB_PATH","./bot.db")
    risk_fraction: float = float(os.getenv("RISK_FRACTION","0.01"))
    max_daily_loss_pct: float = float(os.getenv("MAX_DAILY_LOSS_PCT","3"))
    paper_start_balance: float = float(os.getenv("PAPER_START_BALANCE","10000"))

CFG = Config()