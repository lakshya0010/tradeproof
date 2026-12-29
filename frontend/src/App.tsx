import { useState } from "react";
import { QueryClient, QueryClientProvider, useQuery, useMutation } from "@tanstack/react-query";
import { buildSpec, getBars, getSymbols, previewStrategy, type Cond } from "./api";
import { CandleChart } from "./CandleChart";
import { CondEditor } from "./CondEditor";
import { runBacktest } from "./api";
import { EquityChart } from "./EquityChart";
import { MetricsPanel } from "./MetricsPanel";


const queryClient = new QueryClient();

const sma = (n: number) => ({ type: "sma" as const, n });
const DEFAULT_ENTRY: Cond = { left: sma(20), op: "crosses_above", right: sma(50) };
const DEFAULT_EXIT: Cond = { left: sma(20), op: "crosses_below", right: sma(50) };

function Explorer() {
  const [symbol, setSymbol] = useState("RELIANCE.NS");
  const [entry, setEntry] = useState<Cond>(DEFAULT_ENTRY);
  const [exit, setExit] = useState<Cond>(DEFAULT_EXIT);
  const [stop, setStop] = useState<number | null>(8);
  const [fraction, setFraction] = useState(0.1);

  const symbols = useQuery({ queryKey: ["symbols"], queryFn: getSymbols });
  const bars = useQuery({ queryKey: ["bars", symbol], queryFn: () => getBars(symbol) });
  const preview = useMutation({
    mutationFn: () => previewStrategy(buildSpec(symbol, entry, exit, fraction, stop), symbol),
  });
  const backtest = useMutation({
  mutationFn: () => runBacktest(buildSpec(symbol, entry, exit, fraction, stop)),
});

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold mb-4">TradeProof</h1>
      <select className="bg-slate-800 rounded px-3 py-2 mb-4" value={symbol}
        onChange={(e) => { setSymbol(e.target.value); preview.reset(); }}>
        {symbols.data?.map((s) => <option key={s.symbol} value={s.symbol}>{s.symbol}</option>)}
      </select>

      <div className="bg-slate-900 rounded p-4 mb-4">
        <CondEditor title="Buy when" value={entry} onChange={setEntry} />
        <CondEditor title="Sell when" value={exit} onChange={setExit} />
        <div className="flex gap-4 items-center text-sm">
          <label>Stop loss %
            <input type="number" className="bg-slate-800 rounded px-2 py-1 w-20 ml-2" value={stop ?? ""}
              onChange={(e) => setStop(e.target.value ? Number(e.target.value) : null)} />
          </label>
          <label>Position size
            <input type="number" step="0.05" className="bg-slate-800 rounded px-2 py-1 w-20 ml-2" value={fraction}
              onChange={(e) => setFraction(Number(e.target.value))} />
          </label>
          <button className="bg-emerald-600 hover:bg-emerald-500 rounded px-4 py-2 font-semibold"
            onClick={() => preview.mutate()}>
            Show signals
          </button>
          <button className="bg-sky-600 hover:bg-sky-500 rounded px-4 py-2 font-semibold"
            onClick={() => backtest.mutate()} disabled={backtest.isPending}>
            {backtest.isPending ? "Running…" : "Run backtest"}
          </button>
        </div>
        {preview.isError && <pre className="text-red-400 text-xs mt-2 whitespace-pre-wrap">{String(preview.error)}</pre>}
        {preview.data && <p className="text-sm text-slate-400 mt-2">
          {preview.data.entries.length} buy signals, {preview.data.exits.length} sell signals
        </p>}
      </div>

      {bars.isLoading && <p>Loading…</p>}
      {bars.data && <CandleChart bars={bars.data} preview={preview.data} />}
      {backtest.isError && <pre className="text-red-400 text-xs whitespace-pre-wrap">{String(backtest.error)}</pre>}
      {backtest.data && (
        <>
          <MetricsPanel r={backtest.data} />
          <EquityChart equity={backtest.data.equity} benchmark={backtest.data.benchmark} />
        </>
      )}
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Explorer />
    </QueryClientProvider>
  );
}