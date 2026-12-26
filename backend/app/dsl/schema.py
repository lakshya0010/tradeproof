from typing import Annotated, Literal, Union
from pydantic import Field, BaseModel

IndicatorName = Literal["sma", "ema", "rsi", "atr", "momentum", "volatility"]

class IndicatorOperand(BaseModel):
    kind: Literal["indicator"] = "indicator"
    name: IndicatorName
    period: int = Field(ge=2, le=400)

class PriceOperand(BaseModel):
    kind: Literal["price"] = "price"
    field: Literal["open","high","close","low"] = "close"

class ConstOperand(BaseModel):
    kind: Literal["const"] = "const"
    value: float

Operand = Annotated[
    Union[IndicatorOperand, PriceOperand, ConstOperand], Field(discriminator="kind")
]

class Compare(BaseModel):
    type: Literal["compare"] = "compare"
    op: Literal["gt", "lt", "crosses_above", "crosses_below"]
    left: Operand
    right: Operand

class Group(BaseModel):
    type: Literal["group"] = "group"
    logic: Literal["all", "any"]
    rules: list[Union[Compare, "Group"]] = Field(min_length=1)

Rule = Union[Compare,Group]

class Sizing(BaseModel):
    fraction: float = Field(gt=0, le=1)

class Risk(BaseModel):
    stop_loss_pct: float | None = Field(default=None, gt=0, le=50)

class StrategySpec(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    universe: list[str] = Field(min_length=1, max_length=10)
    entry: Group
    exit: Group
    sizing: Sizing
    risk: Risk = Risk()

