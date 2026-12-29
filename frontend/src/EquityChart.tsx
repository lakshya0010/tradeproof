import { useEffect, useRef } from "react";
import { LineSeries, createChart } from "lightweight-charts";
import type { Point } from "./api";

export function EquityChart({ equity, benchmark }: { equity: Point[]; benchmark: Point[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const chart = createChart(ref.current, {
      height: 320, autoSize: true,
      layout: { background: { color: "#0f172a" }, textColor: "#cbd5e1" },
      grid: { vertLines: { color: "#1e293b" }, horzLines: { color: "#1e293b" } },
    });
    chart.addSeries(LineSeries, { color: "#22c55e", lineWidth: 2, title: "Strategy" }).setData(equity);
    chart.addSeries(LineSeries, { color: "#64748b", lineWidth: 2, title: "Buy & hold" }).setData(benchmark);
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [equity, benchmark]);
  return <div ref={ref} className="w-full" />;
}