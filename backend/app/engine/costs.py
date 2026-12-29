from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class CostModel:
    """Percent values are in %. Approximate Indian delivery-trade charges; verify against your broker."""
    brokerage_pct: float = 0.0     # delivery is free at many brokers
    stt_pct: float = 0.1           # on both buy and sell
    exchange_pct: float = 0.00297  # NSE transaction charge
    sebi_pct: float = 0.0001
    stamp_pct: float = 0.015       # buy side only
    gst_pct: float = 18.0          # on brokerage + exchange + sebi
    dp_flat_sell: float = 15.93    # depository charge per sell (incl. GST)
    slippage_bps: float = 5.0      # 5 bps = 0.05%

    def as_array(self) -> np.ndarray:
        return np.array([self.brokerage_pct, self.stt_pct, self.exchange_pct, self.sebi_pct,
                         self.stamp_pct, self.gst_pct, self.dp_flat_sell, self.slippage_bps],
                        dtype=np.float64)