# ============================================================
#  backtest.py  —  Event-driven backtester
# ============================================================
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Type
from strategies.base_strategy import BaseStrategy, Trade
from risk_manager import RiskManager
from config import BACKTEST, SYMBOLS, TIMEFRAME


class BacktestResult:
    def __init__(self, bot_name: str, symbol: str, trades: list[Trade],
                 equity_curve: list[float], initial: float):
        self.bot_name     = bot_name
        self.symbol       = symbol
        self.trades       = trades
        self.equity_curve = equity_curve
        self.initial      = initial

    @property
    def total_pnl(self): return sum(t.pnl for t in self.trades)
    @property
    def win_rate(self):
        if not self.trades: return 0
        return sum(1 for t in self.trades if t.pnl > 0) / len(self.trades) * 100
    @property
    def max_drawdown(self):
        peak = self.initial
        dd   = 0.0
        eq   = self.initial
        for p in self.equity_curve:
            eq   = p
            if eq > peak: peak = eq
            dd = max(dd, (peak - eq) / peak * 100)
        return dd
    @property
    def sharpe(self):
        returns = pd.Series(self.equity_curve).pct_change().dropna()
        if returns.std() == 0: return 0
        return (returns.mean() / returns.std()) * np.sqrt(252 * 288)  # 5m bars/day
    @property
    def profit_factor(self):
        wins  = sum(t.pnl for t in self.trades if t.pnl > 0)
        losses = abs(sum(t.pnl for t in self.trades if t.pnl < 0))
        return wins / losses if losses > 0 else float("inf")

    def summary(self) -> str:
        return (f"[{self.bot_name}] {self.symbol} | "
                f"Trades: {len(self.trades)} | "
                f"Win: {self.win_rate:.1f}% | "
                f"PnL: ${self.total_pnl:+.2f} | "
                f"MaxDD: {self.max_drawdown:.1f}% | "
                f"Sharpe: {self.sharpe:.2f} | "
                f"PF: {self.profit_factor:.2f}")


def run_backtest(StrategyClass: Type[BaseStrategy],
                 df: pd.DataFrame,
                 symbol: str,
                 initial_capital: float = None) -> BacktestResult:
    capital   = initial_capital or BACKTEST["initial_capital"]
    fee_pct   = BACKTEST["fee_pct"] / 100
    slip_pct  = BACKTEST["slippage_pct"] / 100
    strategy  = StrategyClass()
    rm        = RiskManager(capital)
    trades: list[Trade] = []
    equity_curve = [capital]

    open_pos  = None   # {side, entry, size_usd, sl, tp, entry_time, reason}
    min_bars  = 30

    for i in range(min_bars, len(df)):
        window = df.iloc[: i + 1].copy()
        cur    = window.iloc[-1]
        price  = float(cur["close"])
        ts     = window.index[-1]

        # ── Check open position exit ──────────────────────────
        if open_pos:
            hit_sl = hit_tp = False
            if open_pos["side"] == "BUY":
                hit_sl = price <= open_pos["sl"]
                hit_tp = price >= open_pos["tp"]
            else:
                hit_sl = price >= open_pos["sl"]
                hit_tp = price <= open_pos["tp"]

            if hit_sl or hit_tp:
                exit_price = open_pos["sl"] if hit_sl else open_pos["tp"]
                exit_price *= (1 + slip_pct) if open_pos["side"] == "BUY" else (1 - slip_pct)

                if open_pos["side"] == "BUY":
                    raw_pnl = open_pos["size_usd"] * (exit_price - open_pos["entry"]) / open_pos["entry"]
                else:
                    raw_pnl = open_pos["size_usd"] * (open_pos["entry"] - exit_price) / open_pos["entry"]

                fee  = open_pos["size_usd"] * fee_pct * 2
                pnl  = raw_pnl - fee
                rm.record_pnl(pnl)
                rm.position_closed()

                trades.append(Trade(
                    bot=strategy.name, symbol=symbol,
                    side=open_pos["side"],
                    size_usd=open_pos["size_usd"],
                    entry_price=open_pos["entry"],
                    exit_price=exit_price,
                    pnl=pnl,
                    reason_entry=open_pos["reason"],
                    reason_exit="SL" if hit_sl else "TP",
                    entry_time=open_pos["entry_time"],
                    exit_time=ts,
                ))
                equity_curve.append(rm.equity)
                open_pos = None

        # ── Generate new signal ───────────────────────────────
        if open_pos is None and not rm.state.halted:
            sig = strategy.generate_signal(window)
            if sig.side != "NONE":
                sig.symbol = symbol
                approved, msg = rm.approve(sig.size_usd, symbol)
                if approved:
                    entry = sig.price * (1 + slip_pct if sig.side == "BUY" else 1 - slip_pct)
                    open_pos = {
                        "side":       sig.side,
                        "entry":      entry,
                        "size_usd":   sig.size_usd,
                        "sl":         sig.stop_loss,
                        "tp":         sig.take_profit,
                        "entry_time": ts,
                        "reason":     sig.reason,
                    }
                    rm.position_opened()

    strategy.trades = trades
    return BacktestResult(strategy.name, symbol, trades, equity_curve, capital)


# ── CLI runner ───────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")
    from exchange import BinanceClient
    from strategies import MACDStrategy, RSIVWAPStrategy, CVDStrategy

    client   = BinanceClient()
    results  = []

    print(f"Fetching historical data {BACKTEST['start']} → {BACKTEST['end']} …")
    for symbol in SYMBOLS:
        df = client.get_historical_klines(
            symbol, TIMEFRAME, BACKTEST["start"], BACKTEST["end"])
        print(f"  {symbol}: {len(df)} bars")

        for Cls in [MACDStrategy, RSIVWAPStrategy, CVDStrategy]:
            res = run_backtest(Cls, df, symbol)
            results.append(res)
            print(" ", res.summary())

    total_pnl = sum(r.total_pnl for r in results)
    print(f"\n{'='*60}")
    print(f"COMBINED PnL: ${total_pnl:+.2f}")
    print(f"{'='*60}")
