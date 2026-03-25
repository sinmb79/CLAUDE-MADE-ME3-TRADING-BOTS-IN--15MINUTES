# ============================================================
#  strategies/rsi_vwap_strategy.py  —  Reversal bot
# ============================================================
import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy, Signal
from config import RSI_VWAP_PARAMS, RISK


class RSIVWAPStrategy(BaseStrategy):
    """
    Counter-trend: enters when crowd panics (RSI extreme) AND
    price has deviated significantly from VWAP.
    Entry  : RSI < 30 + price < VWAP  → BUY (oversold)
             RSI > 70 + price > VWAP  → SELL (overbought)
    Filter : only trade if RSI is diverging FROM extreme (turning)
    """

    def __init__(self):
        super().__init__("RSI", RSI_VWAP_PARAMS)
        self.rsi_period = self.params["rsi_period"]

    def _rsi(self, close: pd.Series) -> pd.Series:
        delta  = close.diff()
        gain   = delta.clip(lower=0)
        loss   = (-delta).clip(lower=0)
        avg_g  = gain.ewm(com=self.rsi_period - 1, adjust=False).mean()
        avg_l  = loss.ewm(com=self.rsi_period - 1, adjust=False).mean()
        rs     = avg_g / avg_l.replace(0, np.nan)
        return 100 - (100 / (1 + rs))

    def _vwap(self, df: pd.DataFrame) -> pd.Series:
        tp  = (df["high"] + df["low"] + df["close"]) / 3
        vol = df["volume"]
        n   = self.params["vwap_period"]
        return (tp * vol).rolling(n).sum() / vol.rolling(n).sum()

    def generate_signal(self, df: pd.DataFrame) -> Signal:
        df       = df.copy()
        df["rsi"]  = self._rsi(df["close"])
        df["vwap"] = self._vwap(df)

        cur   = df.iloc[-1]
        prv   = df.iloc[-2]
        price = float(cur["close"])
        rsi   = float(cur["rsi"])
        vwap  = float(cur["vwap"])

        # Oversold + price below VWAP + RSI turning up
        if (rsi < self.params["rsi_oversold"] and
                price < vwap and
                cur["rsi"] > prv["rsi"]):
            size = self.params["max_size_usd"]
            sl = price * (1 - RISK["default_stop_loss_pct"] / 100)
            tp = price * (1 + RISK["default_take_profit_pct"] / 100)
            self._log(f"RSI divergence BUY rsi={rsi:.1f} price={price:.4f} vwap={vwap:.4f}")
            return Signal("BUY", "", price, size, sl, tp,
                          f"RSI={rsi:.1f} oversold + below VWAP")

        # Overbought + price above VWAP + RSI turning down
        if (rsi > self.params["rsi_overbought"] and
                price > vwap and
                cur["rsi"] < prv["rsi"]):
            size = self.params["max_size_usd"]
            sl = price * (1 + RISK["default_stop_loss_pct"] / 100)
            tp = price * (1 - RISK["default_take_profit_pct"] / 100)
            self._log(f"RSI divergence SELL rsi={rsi:.1f} price={price:.4f} vwap={vwap:.4f}")
            return Signal("SELL", "", price, size, sl, tp,
                          f"RSI={rsi:.1f} overbought + above VWAP")

        return Signal("NONE", "", price, 0, 0, 0, "")
