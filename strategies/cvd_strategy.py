# ============================================================
#  strategies/cvd_strategy.py  —  CVD Divergence bot
# ============================================================
import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy, Signal
from config import CVD_PARAMS, RISK


class CVDStrategy(BaseStrategy):
    """
    Cumulative Volume Delta divergence.
    CVD = cumulative sum of (buy_vol - sell_vol).
    Approximation from OHLCV:
        buy_vol  ≈ volume * (close - low) / (high - low)
        sell_vol ≈ volume - buy_vol

    Divergence signal:
        Price makes new high  BUT CVD does not  → bearish div → SELL
        Price makes new low   BUT CVD does not  → bullish div → BUY
    """

    def __init__(self):
        super().__init__("CVD", CVD_PARAMS)
        self.lookback = self.params["lookback"]
        self.div_pct  = self.params["divergence_pct"] / 100

    def _cvd(self, df: pd.DataFrame) -> pd.Series:
        hl    = (df["high"] - df["low"]).replace(0, np.nan)
        buy_vol  = df["volume"] * (df["close"] - df["low"]) / hl
        sell_vol = df["volume"] - buy_vol
        delta    = buy_vol - sell_vol
        return delta.cumsum()

    def generate_signal(self, df: pd.DataFrame) -> Signal:
        df       = df.copy()
        df["cvd"] = self._cvd(df)
        n         = self.lookback
        cur       = df.iloc[-1]
        window    = df.iloc[-n:]
        price     = float(cur["close"])
        cvd_now   = float(cur["cvd"])

        price_max = float(window["close"].max())
        price_min = float(window["close"].min())
        cvd_max   = float(window["cvd"].max())
        cvd_min   = float(window["cvd"].min())

        # Bullish divergence: price near low BUT CVD not making new low
        price_near_low = price <= price_min * (1 + self.div_pct)
        cvd_not_low    = cvd_now > cvd_min * (1 + self.div_pct * 2)

        if price_near_low and cvd_not_low:
            size = self.params["max_size_usd"]
            sl = price * (1 - RISK["default_stop_loss_pct"] / 100)
            tp = price * (1 + RISK["default_take_profit_pct"] / 100)
            self._log(f"Vol mismatch BUY: price@low cvd={cvd_now:.0f} cvd_min={cvd_min:.0f}")
            return Signal("BUY", "", price, size, sl, tp,
                          f"Bullish CVD div: price near low, CVD holding")

        # Bearish divergence: price near high BUT CVD not making new high
        price_near_high = price >= price_max * (1 - self.div_pct)
        cvd_not_high    = cvd_now < cvd_max * (1 - self.div_pct * 2)

        if price_near_high and cvd_not_high:
            size = self.params["max_size_usd"]
            sl = price * (1 + RISK["default_stop_loss_pct"] / 100)
            tp = price * (1 - RISK["default_take_profit_pct"] / 100)
            self._log(f"Bid stack drop SELL: price@high cvd={cvd_now:.0f} cvd_max={cvd_max:.0f}")
            return Signal("SELL", "", price, size, sl, tp,
                          f"Bearish CVD div: price near high, CVD fading")

        return Signal("NONE", "", price, 0, 0, 0, "")
