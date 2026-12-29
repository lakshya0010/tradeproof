import type { Cond, Operand } from "./api";

const TYPES = ["sma", "ema", "rsi", "atr", "momentum", "volatility", "close", "const"] as const;
const OPS = ["gt", "lt", "crosses_above", "crosses_below"];

function OperandInput({ v, onChange }: { v: Operand; onChange: (o: Operand) => void }) {
  return (
    <span className="inline-flex gap-1">
      <select className="bg-slate-800 rounded px-2 py-1" value={v.type}
        onChange={(e) => onChange({ ...v, type: e.target.value as Operand["type"] })}>
        {TYPES.map((t) => <option key={t}>{t}</option>)}
      </select>
      {v.type !== "close" && (
        <input type="number" className="bg-slate-800 rounded px-2 py-1 w-20" value={v.n}
          onChange={(e) => onChange({ ...v, n: Number(e.target.value) })} />
      )}
    </span>
  );
}

export function CondEditor({ title, value, onChange }:
  { title: string; value: Cond; onChange: (c: Cond) => void }) {
  return (
    <div className="mb-3">
      <div className="text-sm text-slate-400 mb-1">{title}</div>
      <div className="flex flex-wrap gap-2 items-center">
        <OperandInput v={value.left} onChange={(left) => onChange({ ...value, left })} />
        <select className="bg-slate-800 rounded px-2 py-1" value={value.op}
          onChange={(e) => onChange({ ...value, op: e.target.value })}>
          {OPS.map((o) => <option key={o}>{o}</option>)}
        </select>
        <OperandInput v={value.right} onChange={(right) => onChange({ ...value, right })} />
      </div>
    </div>
  );
}