import type { BacktestResult } from "./api";

const pct = (x: number | null) => (x == null ? "–" : `${(x * 100).toFixed(1)}%`);
const num = (x: number | null) => (x == null ? "–" : x.toFixed(2));

export function MetricsPanel({ r }: { r: BacktestResult }) {
  const m = r.metrics, b = r.benchmark_metrics;
  const cards: [string, string, string?][] = [
    ["Total return", pct(m.total_return), `buy&hold ${pct(b.total_return)}`],
    ["CAGR", pct(m.cagr), `buy&hold ${pct(b.cagr)}`],
    ["Sharpe", num(m.sharpe), `buy&hold ${num(b.sharpe)}`],
    ["Max drawdown", pct(m.max_drawdown), `buy&hold ${pct(b.max_drawdown)}`],
    ["Trades", String(m.trades), `win rate ${pct(m.win_rate)}`],
    ["Time in market", pct(m.exposure)],
    ["Total costs", m.total_costs == null ? "–" : `₹${Math.round(m.total_costs).toLocaleString("en-IN")}`],
  ];
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3 my-4">
      {cards.map(([label, value, sub]) => (
        <div key={label} className="bg-slate-900 rounded p-3">
          <div className="text-xs text-slate-400">{label}</div>
          <div className="text-xl font-semibold">{value}</div>
          {sub && <div className="text-xs text-slate-500">{sub}</div>}
        </div>
      ))}
    </div>
  );
}