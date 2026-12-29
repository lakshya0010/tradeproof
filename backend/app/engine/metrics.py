import math
import numpy as np
import pandas as pd

def _f(x):
    x = float(x)
    return x if math.isfinite(x) else None

def compute_metrics(equity: pd.Series, trades: pd.DataFrame, exposure: float, rf: float = 0.0) -> dict:
    r = equity.pct_change().dropna()
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    growth = equity.iloc[-1] / equity.iloc[0]
    cagr = growth ** (1 / years) - 1 if years > 0 else float("nan")
    vol = r.std() * np.sqrt(252)
    sharpe = (r.mean() * 252 - rf) / vol if vol > 0 else 0.0
    max_dd = (equity / equity.cummax() - 1).min()
    n = len(trades)
    out = {
        "total_return": _f(growth - 1), "cagr": _f(cagr), "ann_vol": _f(vol),
        "sharpe": _f(sharpe), "max_drawdown": _f(max_dd),
        "calmar": _f(cagr / abs(max_dd)) if max_dd < 0 else None,
        "trades": n, "exposure": _f(exposure),
        "win_rate": _f((trades["pnl"] > 0).mean()) if n else None,
        "avg_trade_pnl": _f(trades["pnl"].mean()) if n else None,
        "total_costs": _f(trades["cost"].sum()) if n else 0.0,
        "turnover_per_year": _f(((trades["entry_px"] + trades["exit_px"]) * trades["shares"]).sum()
                                / equity.mean() / years) if n and years > 0 else None,
    }
    return out