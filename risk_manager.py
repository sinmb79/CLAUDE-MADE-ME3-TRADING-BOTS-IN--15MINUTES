# ============================================================
#  risk_manager.py  —  Global risk enforcement
# ============================================================
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional
from config import RISK


@dataclass
class RiskState:
    daily_pnl:       float = 0.0
    daily_start_equity: float = 0.0
    open_positions:  int   = 0
    halted:          bool  = False
    halt_reason:     str   = ""
    session_date:    date  = field(default_factory=date.today)


class RiskManager:
    def __init__(self, initial_equity: float):
        self.equity  = initial_equity
        self.peak    = initial_equity
        self.state   = RiskState(daily_start_equity=initial_equity)

    # ── Called before every order ─────────────────────────────
    def approve(self, size_usd: float, symbol: str) -> tuple[bool, str]:
        self._reset_daily_if_needed()

        if self.state.halted:
            return False, f"HALTED: {self.state.halt_reason}"

        if self.state.open_positions >= RISK["max_open_positions"]:
            return False, f"Max open positions ({RISK['max_open_positions']}) reached"

        drawdown_pct = (self.state.daily_start_equity - self.equity) / \
                        self.state.daily_start_equity * 100
        if drawdown_pct >= RISK["max_daily_drawdown_pct"]:
            self._halt(f"Daily drawdown {drawdown_pct:.1f}% ≥ limit {RISK['max_daily_drawdown_pct']}%")
            return False, self.state.halt_reason

        max_size = self.equity * RISK["max_risk_per_trade_pct"] / 100
        if size_usd > max_size:
            return False, f"Size ${size_usd} exceeds risk limit ${max_size:.2f}"

        return True, "OK"

    # ── Called after each trade closes ───────────────────────
    def record_pnl(self, pnl: float):
        self.equity           += pnl
        self.state.daily_pnl  += pnl
        if self.equity > self.peak:
            self.peak = self.equity

    def position_opened(self):
        self.state.open_positions += 1

    def position_closed(self):
        self.state.open_positions = max(0, self.state.open_positions - 1)

    @property
    def max_drawdown_pct(self) -> float:
        if self.peak == 0:
            return 0.0
        return (self.peak - self.equity) / self.peak * 100

    @property
    def risk_exposure_pct(self) -> float:
        used = self.state.open_positions * RISK["max_risk_per_trade_pct"]
        return min(used, 100.0)

    def _halt(self, reason: str):
        self.state.halted      = True
        self.state.halt_reason = reason

    def _reset_daily_if_needed(self):
        today = date.today()
        if self.state.session_date != today:
            self.state.session_date      = today
            self.state.daily_pnl         = 0.0
            self.state.daily_start_equity = self.equity
            self.state.halted            = False
            self.state.halt_reason       = ""
