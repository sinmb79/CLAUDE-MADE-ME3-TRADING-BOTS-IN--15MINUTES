# ============================================================
#  strategies/macd_strategy.py  —  Momentum bot (MACD 3/15/3)
# ============================================================
import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy, Signal
from config import MACD_PARAMS, RISK


class MACDStrategy(BaseStrategy):
    """
    Catches momentum shifts via MACD crossover.
    Fast=3, Slow=15, Signal=3 — very sensitive for crypto 5m.
    Entry : MACD line crosses above/below signal line
    Exit  : opposite cross or stop/TP hit
    """

    def __init__(self):
        super().__init__("MACD", MACD_PARAMS)
        self.fast   = self.params["fast"]
        self.slow   = self.params["slow"]
        self.signal = self.params["signal"]

    def _compute(self, df: pd.DataFrame) -> pd.DataFrame:
        close = df["close"]
        ema_fast   = close.ewm(span=self.fast,   adjust=False).mean()
        ema_slow   = close.ewm(span=self.slow,   adjust=False).mean()
        macd_line  = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=self.signal, adjust=False).mean()
        hist        = macd_line - signal_line

        df = df.copy()
        df["macd"]      = macd_line
        df["macd_sig"]  = signal_line
        df["macd_hist"] = hist
        return df

    def generate_signal(self, df: pd.DataFrame) -> Signal:
        df  = self._compute(df)
        cur = df.iloc[-1]
        prv = df.iloc[-2]
        price = float(cur["close"])

        # Bullish crossover
        if prv["macd"] < prv["macd_sig"] and cur["macd"] > cur["macd_sig"]:
            if cur["macd"] < 0:          # prefer crosses below zero line (stronger)
                size = self.params["max_size_usd"]
            else:
                size = self.params["min_size_usd"]
            sl = price * (1 - RISK["default_stop_loss_pct"] / 100)
            tp = price * (1 + RISK["default_take_profit_pct"] / 100)
            self._log(f"Signal break → BUY {size}$ @ {price:.4f}")
            return Signal("BUY", str(cur.get("symbol", "")), price, size, sl, tp,
                          f"MACD cross up hist={cur['macd_hist']:.5f}")

        # Bearish crossover
        if prv["macd"] > prv["macd_sig"] and cur["macd"] < cur["macd_sig"]:
            size = self.params["max_size_usd"] if cur["macd"] > 0 else self.params["min_size_usd"]
            sl = price * (1 + RISK["default_stop_loss_pct"] / 100)
            tp = price * (1 - RISK["default_take_profit_pct"] / 100)
            self._log(f"Bearish div → SELL {size}$ @ {price:.4f}")
            return Signal("SELL", str(cur.get("symbol", "")), price, size, sl, tp,
                          f"MACD cross down hist={cur['macd_hist']:.5f}")

        return Signal("NONE", "", price, 0, 0, 0, "")
