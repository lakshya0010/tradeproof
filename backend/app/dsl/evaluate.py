import pandas as pd
from app.dsl import indicators as ind
from app.dsl.schema import (Compare,ConstOperand,PriceOperand,StrategySpec,Group,IndicatorOperand)

def label(op)->str:
    if isinstance(op,IndicatorOperand):
        return f"{op.name}({op.period})"
    if isinstance(op, PriceOperand):
        return op.field
    return str(op.value)

def eval_operand(op, df:pd.DataFrame) -> pd.Series:
    if isinstance(op,ConstOperand):
        return pd.Series(op.value, index=df.index)
    if isinstance(op, PriceOperand):
        return df[op.field]
    n = op.period
    if op.name == "atr":
        return ind.atr(df["high"], df["low"], df["close"], n)
    return getattr(ind, op.name)(df["close"], n)

def eval_rule(rule, df:pd.DataFrame) -> pd.Series:
    if isinstance(rule, Compare):
        l,r = eval_operand(rule.left, df), eval_operand(rule.right, df)
        if rule.op == "gt":
            return l>r
        if rule.op == "lt":
            return l < r
        if rule.op == "crosses_above":
            return (l > r) & (l.shift(1) <= r.shift(1))
        return (l < r) & (l.shift(1) >= r.shift(1))
    parts = [eval_rule(x,df) for x in rule.rules]
    out = parts[0]
    for p in parts[1:]:
        out = (out & p) if rule.logic == "all" else (out | p)
    return out

def collect_operands(rule):
    if isinstance(rule, Compare):
        yield rule.left
        yield rule.right
    else:
        for x in rule.rules:
            yield from collect_operands(x)

def generate_signals(spec: StrategySpec, df: pd.DataFrame):
    """Signals are computed at the CLOSE of each day. Trading on them happens next day (Day 4)."""
    return eval_rule(spec.entry, df), eval_rule(spec.exit, df)

