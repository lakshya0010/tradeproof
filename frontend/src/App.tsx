import { useState } from 'react';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { getBars, getSymbols } from './api';
import { CandleChart } from './CandleChart';

const queryClient = new QueryClient();

function Explorer() {
  const [symbol, setSymbol] = useState("RELIANCE.NS");
  const symbols = useQuery({queryKey: ["symbols"], queryFn: getSymbols});
  const bars = useQuery({ queryKey: ["bars", symbol], queryFn: () => getBars(symbol) });

  return(
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6">
      <h1 className="text-2xl font-bold mb-4">Proof</h1>
      <select
          className="bg-slate-800 rounded px-3 py-2 mb-4"
          value={symbol}
          onChange={(e) => setSymbol(e.target.value)}
      >
          {symbols.data?.map((s)=>(
            <option key={s.symbol} value={s.symbol}>{s.symbol} ({s.rows} days)</option>
          ))}
      </select>
      {bars.isLoading && <p>Loading…</p>}
      {bars.isError && <p className="text-red-400">Could not load data.</p>}
      {bars.data && <CandleChart bars={bars.data} />}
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
