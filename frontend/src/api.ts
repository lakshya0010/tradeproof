const API = "http://localhost:8000";

export type SymbolInfo = {symbol: string, first: string, last: string, row: number}
export type Bar = {time: string, open: number, high: number, low: number, close: number, adj_close: number, volume: number}

export const getSymbols = (): Promise<SymbolInfo[]> =>
    fetch(`${API}/symbols`).then((r)=>r.json());
export const getBars = (symbol: string): Promise<Bar[]> =>
    fetch(`${API}/bars/${symbol}`).then((r)=>r.json());
