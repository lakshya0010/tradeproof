import datetime as dt
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from app.data.loader import load_ohlc
from app.dsl.evaluate import generate_signals
from app.dsl.schema import StrategySpec
from app.engine.costs import CostModel
from app.engine.kernel import simulate
from app.engine.metrics import compute_metrics
from typing import Callable

WHY = np.array(["signal", "stop", "end"])

def _series_out(s: pd.Series):
    return [{"time": d.strftime("%Y-%m-%d"), "value": round(float(v), 2)} for d, v in s.items()]

def _run_symbol(sym, df, entry, exit_, spec, costs, cap):
    out = simulate(
        df["open"].to_numpy(np.float64), df["high"].to_numpy(np.float64),
        df["low"].to_numpy(np.float64), df["close"].to_numpy(np.float64),
        entry.to_numpy(dtype=bool), exit_.to_numpy(dtype=bool),
        spec.sizing.fraction, spec.risk.stop_loss_pct or 0.0, cap, costs.as_array(),
    )
    eq, held, ti, to, tip, top, tsh, tpnl, tcost, twhy = out
    idx = df.index
    trades = pd.DataFrame({
        "symbol": sym, "entry_date": idx[ti], "exit_date": idx[to],
        "entry_px": tip, "exit_px": top, "shares": tsh,
        "pnl": tpnl, "cost": tcost, "reason": WHY[twhy],
    })
    return pd.Series(eq, index=idx), float((held > 0).mean()), trades

def run_backtest(db: Session, spec: StrategySpec, start: dt.date, capital: float,
                 costs: CostModel = CostModel(), progress: Callable[[float,str], None] | None = None) -> dict:
    progress = progress or (lambda pct, text: None)
    progress(0.02, "Starting")
    cap = capital / len(spec.universe)
    sleeves, benches, trade_frames, exposures = {}, {}, [], []
    n = len(spec.universe)

    for k,sym in enumerate(spec.universe):
        progress(0.05 + 0.85 * k / n, f"Simulating {sym}")
        df = load_ohlc(db, sym)
        if df.empty:
            raise ValueError(f"no data for {sym}")
        entry, exit_ = generate_signals(spec, df)      # computed on FULL history (indicator warm-up)
        df.index = pd.to_datetime(df.index)
        entry.index = exit_.index = df.index
        keep = df.index >= pd.Timestamp(start)
        df, entry, exit_ = df[keep], entry[keep], exit_[keep]
        if len(df) < 60:
            raise ValueError(f"not enough data for {sym} after {start}")
        eq, expo, trades = _run_symbol(sym, df, entry, exit_, spec, costs, cap)
        sleeves[sym], exposures = eq, exposures + [expo]
        benches[sym] = df["close"] / df["close"].iloc[0] * cap
        trade_frames.append(trades)
        
    progress(0.92, "Computing metrics")

    equity = pd.DataFrame(sleeves).ffill().fillna(cap).sum(axis=1)
    bench = pd.DataFrame(benches).ffill().fillna(cap).sum(axis=1)
    trades = pd.concat(trade_frames, ignore_index=True)
    exposure = float(np.mean(exposures))

    metrics = compute_metrics(equity, trades, exposure)
    bench_metrics = compute_metrics(bench, trades.iloc[0:0], 1.0)
    dd = (equity / equity.cummax() - 1) * 100

    t = trades.copy()
    for col in ("entry_date", "exit_date"):
        t[col] = t[col].dt.strftime("%Y-%m-%d")
    return {
        "metrics": metrics,
        "benchmark_metrics": {k: bench_metrics[k] for k in ("total_return", "cagr", "sharpe", "max_drawdown")},
        "equity": _series_out(equity),
        "benchmark": _series_out(bench),
        "drawdown": _series_out(dd),
        "trades": t.round(2).to_dict("records"),
    }