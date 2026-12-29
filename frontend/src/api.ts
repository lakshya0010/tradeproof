const API = "http://localhost:8000";

export type SymbolInfo = {symbol: string, first: string, last: string, row: number}
export type Bar = {time: string, open: number, high: number, low: number, close: number, adj_close: number, volume: number}

export const getSymbols = (): Promise<SymbolInfo[]> =>
    fetch(`${API}/symbols`).then((r)=>r.json());
export const getBars = (symbol: string): Promise<Bar[]> =>
    fetch(`${API}/bars/${symbol}`).then((r)=>r.json());

export type Operand = {
  type: "sma" | "ema" | "rsi" | "atr" | "momentum" | "volatility" | "close" | "const";
  n: number;
};
export type Cond = { left: Operand; op: string; right: Operand };

const toOperand = (o: Operand) =>
  o.type === "close" ? { kind: "price", field: "close" }
  : o.type === "const" ? { kind: "const", value: o.n }
  : { kind: "indicator", name: o.type, period: o.n };

const toGroup = (c: Cond) => ({
  type: "group", logic: "all",
  rules: [{ type: "compare", op: c.op, left: toOperand(c.left), right: toOperand(c.right) }],
});

export const buildSpec = (symbol: string, entry: Cond, exit: Cond, fraction: number, stop: number | null) => ({
  name: "My strategy",
  universe: [symbol],
  entry: toGroup(entry),
  exit: toGroup(exit),
  sizing: { fraction },
  risk: { stop_loss_pct: stop },
});

export type Preview = {
  entries: string[]; exits: string[];
  overlays: Record<string, { time: string; value: number }[]>;
};

export const previewStrategy = async (spec: unknown, symbol: string): Promise<Preview> => {
  const r = await fetch(`${API}/strategies/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ spec, symbol }),
  });
  if (!r.ok) throw new Error(JSON.stringify(await r.json()));
  return r.json();
};