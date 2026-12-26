# TradeProof — Strategy Stress-Test Lab (SPEC v1, LOCKED)

**One line:** Upload or write a trading strategy → Proof tells you whether its results are real or luck, and how it behaves in a realistic market.

Working name: **Proof**. Deadline: **31 Dec 2026**. Changes to this file only by deliberate decision, logged at the bottom.

---

## 1. Stock basics (read once)

- **Ticker**: a stock's short code. Indian NSE example: `RELIANCE.NS`.
- **Candle / bar (OHLCV)**: for one day: Open, High, Low, Close price, plus Volume traded.
- **Return**: `(today_close / yesterday_close) - 1`.
- **Long**: buy now, hope the price rises. (v1 is long-only. No short selling.)
- **Strategy**: rules for when to buy and sell. Example: "buy when 20-day average crosses above 50-day average; sell when it crosses below."
- **Backtest**: replay a strategy on past prices to see what it would have done.
- **Equity curve**: your account value over time. **Drawdown**: how far it fell from its previous peak.
- **Sharpe ratio**: return per unit of risk (higher is better).
- **Slippage**: you get a worse price than you saw because your order moves the market. **Costs**: brokerage, taxes (STT), etc.
- **Order book**: the live list of buy orders (bids) and sell orders (asks). **Spread** = best ask − best bid.
- **Market order**: buy now at whatever price. **Limit order**: buy only at this price or better.
- **Overfitting**: trying many variations and keeping the lucky one. It looks great on past data and fails live.

## 2. Features (each has a "done" test)

| ID | Feature | Done when |
|---|---|---|
| F1 | Auth + strategies CRUD | Register, login (JWT), save/load strategies |
| F2 | Market data | Nifty 50 daily bars ingested, adjusted, validated, cached |
| F3 | Strategy DSL | JSON strategy validated by Pydantic; indicators SMA, EMA, RSI, ATR, momentum, volatility |
| F4 | Vectorized backtester | Result with costs (brokerage, STT, slippage); metrics: CAGR, Sharpe, max drawdown, win rate, turnover |
| F5 | Async jobs + live progress | Celery runs jobs; progress streams over Redis pub/sub → WebSocket |
| F6 | Overfitting suite | Walk-forward, parameter sweep, block bootstrap, permutation test, Deflated Sharpe, PBO (CSCV), verdict ("X% chance this is luck") |
| F7 | Validation harness | Noise strategies score "likely luck"; planted-edge strategy scores "likely real" (automated test) |
| F8 | Regime analysis | HMM labels calm/trending/crash; per-regime performance |
| F9 | Order book + market simulator | Matching engine (price-time priority) + agents (market maker, noise, trend); user's strategy trades inside it; slippage/impact report; seeded and reproducible |
| F10 | Stress-test replay UI | Live book depth, replay scrubber, paper-vs-simulated PnL |
| F11 | LLM strategy agent | English → DSL JSON → validate → backtest → verdict → revise (max N loops); 20-prompt eval set |
| F12 | Trade-journal coach | Upload broker CSV → bias stats (holding losers, overtrading, etc.) → LLM explains using the real numbers |
| F13 | Production layer | AWS deploy, CI/CD, rate limiting, metrics, error tracking, load test |

**Tiers:** Tier 1 = F1–F8 + F13 basics (days 1–10). Tier 2 = F9–F10 (days 11–13). Tier 3 = F11–F12 (day 14). Day 15 = hardening and docs.

## 3. Architecture

```
React SPA ──REST/WebSocket──> FastAPI ──> Postgres  (users, strategies, runs, results, bars)
                                 │──> Redis     (Celery broker, pub/sub progress, cache, rate limits)
                                 └──> Celery workers (backtest | overfit | simulate | llm queues)
                                          └──> S3 (large result artifacts)
```

Two engines on purpose:
1. **Vectorized backtester** (numpy/numba): fast, used for thousands of variations in F6.
2. **Event-driven simulator** (order book + agents): realistic, used for F9.

## 4. Data model (Postgres)

- `users(id, email, password_hash, created_at)`
- `strategies(id, user_id, name, spec_json, version, created_at)`
- `bars(symbol, date, open, high, low, close, adj_close, volume)` — PK `(symbol, date)`
- `runs(id, user_id, strategy_id, kind[backtest|overfit|simulate|agent], status, params_json, started_at, finished_at, error)`
- `results(run_id, summary_json, artifact_s3_key)`
- `journal_trades(id, user_id, symbol, side, qty, price, ts)`

## 5. API (v1)

```
POST /auth/register  POST /auth/login  GET /me
GET/POST/PUT/DELETE /strategies
GET  /symbols        GET /bars/{symbol}
POST /runs/backtest  POST /runs/overfit  POST /runs/simulate  POST /runs/agent
GET  /runs/{id}      GET /runs/{id}/result
WS   /ws/runs/{id}                 (live progress + partial results)
POST /journal/upload GET /journal/report
GET  /health
```

## 6. Strategy DSL (JSON, validated; never executed as code)

```json
{
  "name": "SMA cross",
  "universe": ["RELIANCE.NS"],
  "entry": {"type": "group", "logic": "all", "rules": [
    {"type": "compare", "op": "crosses_above",
     "left":  {"kind": "indicator", "name": "sma", "period": 20},
     "right": {"kind": "indicator", "name": "sma", "period": 50}}
  ]},
  "exit": {"type": "group", "logic": "all", "rules": [
    {"type": "compare", "op": "crosses_below",
     "left":  {"kind": "indicator", "name": "sma", "period": 20},
     "right": {"kind": "indicator", "name": "sma", "period": 50}}
  ]},
  "sizing": {"fraction": 0.1},
  "risk": {"stop_loss_pct": 8}
}
```

## 7. Engine contracts

- `run_backtest(spec, bars, costs, seed) -> BacktestResult(equity, trades, metrics)`
- `overfit_report(spec, bars, grid, n_trials) -> OverfitReport(dsr, pbo, perm_p, wf_stats, luck_probability, verdict)`
- `simulate(spec, sim_config, seed) -> SimResult(fills, slippage, impact, book_snapshots, pnl_paper_vs_sim)`

## 8. Repo layout

```
proof/
  backend/
    app/
      main.py  config.py  celery_app.py  tasks.py
      api/ (routers)   db/ (models, session)   schemas/ (pydantic)
      data/ (ingestion)   dsl/ (schema, indicators, validator)
      engine/ (backtest, costs, metrics)
      stats/ (walkforward, bootstrap, dsr, pbo, regimes)
      sim/ (orderbook, agents, runner)
      llm/ (agent graph, prompts, evals)
      journal/ (parser, biases)
    tests/   alembic/   Dockerfile   requirements.txt
  frontend/ (Vite + React + TS)
  docker-compose.yml   .github/workflows/ci.yml   SPEC.md   PROGRESS.md
```

## 9. Rules

1. Long-only, daily bars, Nifty 50 for v1.
2. Every run takes a **seed** and is reproducible.
3. No `exec`/`eval` of user or LLM output. JSON DSL only.
4. Statistics are validated by F7 tests before the UI shows them.
5. The simulator UI states clearly: *a model of market friction, not a prediction.*
6. Free-tier only. LLM calls are rate-limited and retried.
7. "Not financial advice" notice in the app.

## 10. Out of scope for v1 (not forever)

Short selling, options pricing, intraday real-time feeds, broker integration, payments.

## 11. Change log

- 2026-12-16: Spec locked.
