# ============================================================
#  config.py  —  Central configuration for all bots
# ============================================================
import os
from dotenv import load_dotenv

load_dotenv()

# ── Binance API ──────────────────────────────────────────────
BINANCE_API_KEY    = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "")
TESTNET            = os.getenv("TESTNET", "true").lower() == "true"   # ALWAYS start on testnet

# ── Trading Universe ─────────────────────────────────────────
SYMBOLS   = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
TIMEFRAME = "5m"          # kline interval for all bots
BASE_CURRENCY = "USDT"

# ── Risk Manager ─────────────────────────────────────────────
RISK = {
    "max_risk_per_trade_pct": 1.0,     # % of account per trade
    "max_open_positions":     3,        # across all bots
    "max_daily_drawdown_pct": 5.0,     # halt all bots if hit
    "default_stop_loss_pct":  2.0,     # per position
    "default_take_profit_pct": 4.0,
}

# ── Strategy Parameters ──────────────────────────────────────
MACD_PARAMS = {
    "fast":   3,
    "slow":  15,
    "signal": 3,
    "min_size_usd": 5,
    "max_size_usd": 50,
}

RSI_VWAP_PARAMS = {
    "rsi_period":     14,
    "rsi_oversold":   30,
    "rsi_overbought": 70,
    "vwap_period":    20,
    "min_size_usd":   1,
    "max_size_usd":   50,
}

CVD_PARAMS = {
    "lookback":       20,
    "divergence_pct": 0.5,   # price vs CVD divergence threshold
    "min_size_usd":   25,
    "max_size_usd":   50,
}

# ── Backtest ─────────────────────────────────────────────────
BACKTEST = {
    "start": "2024-01-01",
    "end":   "2024-12-31",
    "initial_capital": 1000.0,
    "fee_pct": 0.075,        # Binance maker/taker ~0.075%
    "slippage_pct": 0.05,
}

# ── Dashboard ────────────────────────────────────────────────
DASHBOARD_REFRESH_SEC = 2
LOG_DIR = "logs"
