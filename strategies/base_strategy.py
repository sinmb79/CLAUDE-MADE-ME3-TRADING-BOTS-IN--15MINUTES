# ============================================================
#  strategies/base_strategy.py
# ============================================================
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import pandas as pd


@dataclass
class Signal:
    side: str          # "BUY" | "SELL" | "NONE"
    symbol: str
    price: float
    size_usd: float
    stop_loss: float
    take_profit: float
    reason: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Trade:
    bot: str
    symbol: str
    side: str
    size_usd: float
    entry_price: float
    exit_price: float
    pnl: float
    reason_entry: str
    reason_exit: str
    entry_time: datetime
    exit_time: datetime
    tx_hash: str = ""        # filled by live exchange


class BaseStrategy(ABC):
    def __init__(self, name: str, params: dict):
        self.name   = name
        self.params = params
        self.trades: list[Trade] = []
        self.open_position: Optional[dict] = None
        self.log: list[str] = []

    @abstractmethod
    def generate_signal(self, df: pd.DataFrame) -> Signal:
        """Given OHLCV dataframe, return a Signal."""
        ...

    def _log(self, msg: str):
        ts = datetime.utcnow().strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {msg}")
        if len(self.log) > 200:
            self.log = self.log[-200:]

    # ── P&L helpers ──────────────────────────────────────────
    @property
    def total_pnl(self) -> float:
        return sum(t.pnl for t in self.trades)

    @property
    def win_rate(self) -> float:
        if not self.trades:
            return 0.0
        wins = sum(1 for t in self.trades if t.pnl > 0)
        return wins / len(self.trades) * 100

    @property
    def trade_count(self) -> int:
        return len(self.trades)
