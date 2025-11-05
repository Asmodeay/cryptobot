from dataclasses import dataclass
from datetime import date
from .config import CFG

@dataclass
class RiskState:
    start_equity: float
    stop_triggered: bool = False
    stop_date: date | None = None

class RiskManager:
    def __init__(self, fraction:float, max_daily_loss_pct:float, starting_equity:float):
        self.fraction = fraction
        self.max_daily_loss_pct = max_daily_loss_pct
        self.state = RiskState(start_equity=starting_equity)

    def position_size(self, equity:float, price:float) -> float:
        # Fixed-fractional sizing
        usd = max(0.0, equity * self.fraction)
        return usd / price

    def can_trade(self, equity_now:float, today:date) -> bool:
        if self.state.stop_date == today and self.state.stop_triggered:
            return False
        dd = 100.0 * (1 - equity_now / self.state.start_equity)
        if dd >= self.max_daily_loss_pct:
            self.state.stop_triggered = True
            self.state.stop_date = today
            return False
        return True