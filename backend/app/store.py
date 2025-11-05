import sqlite3
from contextlib import contextmanager
from typing import Iterable, Any

class Store:
    def __init__(self, path: str):
        self.path = path
        self._init()

    @contextmanager
    def conn(self):
        con = sqlite3.connect(self.path, check_same_thread=False)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def _init(self):
        with self.conn() as con:
            con.executescript("""
CREATE TABLE IF NOT EXISTS signals(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  symbol TEXT, timeframe TEXT, side TEXT, kind TEXT,
  confidence REAL, price REAL, generated_at TEXT
);
CREATE TABLE IF NOT EXISTS orders(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  symbol TEXT, side TEXT, qty REAL, price REAL,
  status TEXT, created_at TEXT, filled_at TEXT, mode TEXT
);
CREATE TABLE IF NOT EXISTS trades(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  order_id INTEGER, symbol TEXT, side TEXT, qty REAL, price REAL,
  pnl REAL, filled_at TEXT
);
CREATE TABLE IF NOT EXISTS positions(
  symbol TEXT PRIMARY KEY, qty REAL, avg_price REAL,
  realized_pnl REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS equity(
  ts INTEGER, equity REAL
);
""")

    def insert_signal(self, row: dict) -> int:
        with self.conn() as con:
            cur = con.execute("""INSERT INTO signals(symbol,timeframe,side,kind,confidence,price,generated_at)
                                 VALUES(:symbol,:timeframe,:side,:kind,:confidence,:price,:generated_at)""", row)
            return cur.lastrowid

    def insert_order(self, row: dict) -> int:
        with self.conn() as con:
            cur = con.execute("""INSERT INTO orders(symbol,side,qty,price,status,created_at,filled_at,mode)
                                 VALUES(:symbol,:side,:qty,:price,:status,:created_at,:filled_at,:mode)""", row)
            return cur.lastrowid

    def update_order(self, order_id:int, **fields):
        keys = ", ".join([f"{k}=:{k}" for k in fields])
        fields["id"] = order_id
        with self.conn() as con:
            con.execute(f"UPDATE orders SET {keys} WHERE id=:id", fields)

    def upsert_position(self, symbol:str, qty:float, price:float):
        with self.conn() as con:
            cur = con.execute("SELECT qty,avg_price,realized_pnl FROM positions WHERE symbol=?",(symbol,))
            row = cur.fetchone()
            if not row:
                con.execute("INSERT INTO positions(symbol,qty,avg_price) VALUES(?,?,?)",(symbol, qty, price))
                return
            old_qty, old_avg, realized = row["qty"], row["avg_price"], row["realized_pnl"]
            new_qty = old_qty + qty
            if new_qty == 0:
                con.execute("UPDATE positions SET qty=0, avg_price=0 WHERE symbol=?", (symbol,))
                return
            # Weighted average for adds; FIFO-close logic simplified
            if (old_qty >= 0 and qty >= 0) or (old_qty <= 0 and qty <= 0):
                new_avg = (old_qty*old_avg + qty*price) / new_qty
                con.execute("UPDATE positions SET qty=?, avg_price=? WHERE symbol=?", (new_qty,new_avg,symbol))
            else:
                # Closing part of position -> realized PnL
                close_qty = min(abs(qty), abs(old_qty)) * (1 if old_qty>0 else -1)
                pnl = (price - old_avg) * close_qty * (1 if old_qty>0 else -1)
                con.execute("UPDATE positions SET qty=?, realized_pnl=realized_pnl+? WHERE symbol=?",
                            (new_qty, pnl, symbol))

    def insert_trade(self, row: dict) -> int:
        with self.conn() as con:
            cur = con.execute("""INSERT INTO trades(order_id,symbol,side,qty,price,pnl,filled_at)
                                 VALUES(:order_id,:symbol,:side,:qty,:price,:pnl,:filled_at)""", row)
            return cur.lastrowid

    def recent(self, table:str, limit:int=50):
        with self.conn() as con:
            cur = con.execute(f"SELECT * FROM {table} ORDER BY rowid DESC LIMIT ?", (limit,))
            return [dict(x) for x in cur.fetchall()]