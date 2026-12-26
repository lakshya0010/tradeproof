import numpy as np
import pandas as pd

def sma(close:pd.Series, n:int) -> pd.Series:
    return close.rolling(n).mean()

def ema(close:pd.Series, n:int) -> pd.Series:
    out = close.ewm(span=n, adjust=False).mean()
    out.iloc[: n - 1] = np.nan          # not enough history yet
    return out

def rsi(close: pd.Series, n: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    avg_loss = loss.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rs = avg_gain / avg_loss
    return 100 - 100 / (1 + rs)

def atr(high: pd.Series, low: pd.Series, close: pd.Series, n: int) -> pd.Series:
    prev = close.shift(1)
    tr = pd.concat([high - low, (high - prev).abs(), (low - prev).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()

def momentum(close: pd.Series, n: int) -> pd.Series:
    return close.pct_change(n)

def volatility(close: pd.Series, n: int) -> pd.Series:
    return close.pct_change().rolling(n).std() * np.sqrt(252)