import { useEffect, useRef } from "react";
import { CandlestickSeries, LineSeries, createChart, createSeriesMarkers } from "lightweight-charts";
import type { Bar, Preview } from "./api";

const COLORS = ["#38bdf8", "#f59e0b", "#a78bfa", "#f472b6"];

export function CandleChart({ bars, preview }: { bars: Bar[]; preview?: Preview }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ref.current) return;
    const chart = createChart(ref.current, {
      height: 460, autoSize: true,
      layout: { background: { color: "#0f172a" }, textColor: "#cbd5e1" },
      grid: { vertLines: { color: "#1e293b" }, horzLines: { color: "#1e293b" } },
    });
    const candles = chart.addSeries(CandlestickSeries, {
      upColor: "#22c55e", downColor: "#ef4444",
      wickUpColor: "#22c55e", wickDownColor: "#ef4444", borderVisible: false,
    });
    candles.setData(bars.map(({ time, open, high, low, close }) => ({ time, open, high, low, close })));

    if (preview) {
      Object.entries(preview.overlays).forEach(([name, data], i) => {
        const line = chart.addSeries(LineSeries, { color: COLORS[i % COLORS.length], lineWidth: 2, title: name });
        line.setData(data);
      });
      const markers = [
        ...preview.entries.map((t) => ({ time: t, position: "belowBar" as const, color: "#22c55e", shape: "arrowUp" as const, text: "BUY" })),
        ...preview.exits.map((t) => ({ time: t, position: "aboveBar" as const, color: "#ef4444", shape: "arrowDown" as const, text: "SELL" })),
      ].sort((a, b) => (a.time < b.time ? -1 : 1));
      createSeriesMarkers(candles, markers);
    }
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [bars, preview]);

  return <div ref={ref} className="w-full" />;
}