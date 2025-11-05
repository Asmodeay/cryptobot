import numpy as np

def ema(series: list[float], period: int) -> list[float]:
    if len(series) == 0: return []
    k = 2 / (period + 1)
    ema_vals = [series[0]]
    for price in series[1:]:
        ema_vals.append(price * k + ema_vals[-1] * (1 - k))
    return ema_vals

def rsi(series: list[float], period:int=14) -> list[float]:
    if len(series) < period+1: return [50]*len(series)
    deltas = np.diff(series)
    gains = np.maximum(deltas, 0.0)
    losses = np.abs(np.minimum(deltas, 0.0))
    roll_up = np.convolve(gains, np.ones(period), 'valid') / period
    roll_down = np.convolve(losses, np.ones(period), 'valid') / period
    rs = np.divide(roll_up, roll_down, out=np.ones_like(roll_up), where=roll_down!=0)
    rsi_vals = 100 - (100 / (1 + rs))
    pad = [50]*(len(series)-len(rsi_vals))
    return pad + list(rsi_vals)