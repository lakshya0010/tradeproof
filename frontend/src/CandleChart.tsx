import { useEffect, useRef } from "react";
import { CandlestickSeries, createChart } from "lightweight-charts";
import type { Bar } from "./api";

export function CandleChart({bars}: {bars: Bar[]}) {
    const ref = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if(!ref.current) return;
        const chart = createChart(ref.current, {
            height: 460,
            autoSize: true,
            layout: { background: { color: "#0f172a" }, textColor: "#cbd5e1" },
            grid: { vertLines: { color: "#1e293b" }, horzLines: { color: "#1e293b" } },
        });
        const series = chart.addSeries(CandlestickSeries, {
            upColor: "#22c55e", downColor: "#ef4444",
            wickUpColor: "#22c55e", wickDownColor: "#ef4444", borderVisible: false,
        });
        series.setData(bars.map(({time, open, high, low, close}) => ({time,open,high,low,close})));
        chart.timeScale().fitContent();
        return() => chart.remove();
    }, [bars]);
    
    return <div ref={ref} className="w-full" />;
    
}