# 3-Bot Crypto Trading System

> **MACD Momentum · RSI+VWAP Reversal · CVD Divergence**
> Built for Binance · Testnet-first · Python 3.11+

---

## What Is This?

This project runs **three independent algorithmic trading bots** on Binance simultaneously, each using a different strategy to trade BTC, ETH, and SOL on 5-minute candles.

| Bot | Strategy | Market Condition |
|-----|----------|-----------------|
| **MACD** | EMA crossover momentum (3/15/3) | Trending markets |
| **RSI + VWAP** | Counter-trend reversal at extremes | Ranging / overextended moves |
| **CVD** | Cumulative Volume Delta divergence | Volume-price divergence |

All three bots share a single **Risk Manager** that enforces position limits and a daily drawdown halt.

---

## Features

- Backtest on 2024 historical data before going live
- Real-time terminal dashboard (Rich UI)
- Multi-layer risk controls (position limits, daily drawdown halt, per-trade size cap)
- Testnet by default — your real money is never touched until you explicitly flip the switch
- Fully configurable via a single `config.py`

---

## Requirements

- Python **3.11** or higher
- A free [Binance account](https://www.binance.com) (testnet is 100% free, no real money needed)
- Windows / macOS / Linux

---

## Quick Start (5 minutes)

### Step 1 — Clone & install dependencies

```bash
git clone https://github.com/sinmb79/CLAUDE-MADE-ME3-TRADING-BOTS-IN--15MINUTES.git
cd CLAUDE-MADE-ME3-TRADING-BOTS-IN--15MINUTES

pip install -r requirements.txt
```

> Tip: use a virtual environment to keep dependencies isolated:
> ```bash
> python -m venv venv
> source venv/bin/activate      # macOS / Linux
> venv\Scripts\activate         # Windows
> pip install -r requirements.txt
> ```

---

### Step 2 — Get free Binance Testnet API keys

1. Go to **[https://testnet.binance.vision/](https://testnet.binance.vision/)**
2. Log in with your GitHub account
3. Click **"Generate HMAC_SHA256 Key"**
4. Copy the **API Key** and **Secret Key**

> Testnet uses fake money. You can't lose anything.

---

### Step 3 — Configure your keys

```bash
cp .env.example .env
```

Open `.env` and fill in your testnet keys:

```
BINANCE_API_KEY=paste_your_api_key_here
BINANCE_API_SECRET=paste_your_secret_key_here
TESTNET=true
```

**Important:** Keep `TESTNET=true` until you have validated the bot thoroughly.

---

### Step 4 — Run a backtest first

Always validate strategies on historical data before live trading:

```bash
python main.py backtest
```

This fetches 2024 data for BTCUSDT, ETHUSDT, SOLUSDT and prints a summary like:

```
Fetching historical data 2024-01-01 → 2024-12-31 …
  BTCUSDT: 105120 bars
  ETHUSDT: 105120 bars
  SOLUSDT: 105120 bars

[MACD]   BTCUSDT | Trades: 142 | Win: 51.4% | PnL: $+34.21 | MaxDD: 4.1% | Sharpe: 1.23 | PF: 1.41
[RSI]    BTCUSDT | Trades:  87 | Win: 54.0% | PnL: $+19.84 | MaxDD: 3.2% | Sharpe: 0.98 | PF: 1.28
[CVD]    BTCUSDT | Trades:  63 | Win: 49.2% | PnL: $+11.07 | MaxDD: 5.7% | Sharpe: 0.87 | PF: 1.19
...
```

> The backtest takes 2–5 minutes due to Binance API rate limits.

---

### Step 5 — Run live on testnet

```bash
# Option A: Live trading only (logs to logs/live_trader.log)
python main.py live

# Option B: Live trading + real-time terminal dashboard
python main.py dashboard
```

Stop with `Ctrl+C` at any time.

---

## Dashboard

Running `python main.py dashboard` shows a live terminal UI:

```
┌─────────────────── MACD Bot ───────────────────┐
│ [11:32:01] Signal BUY BTCUSDT $50 @ 68234.10  │
│ [11:31:31] No signal — holding                 │
│ ...                                            │
│ P&L: +$12.40 | Trades: 8 | Win: 62.5%         │
└────────────────────────────────────────────────┘
┌──────── Recent Executions ─────────────────────┐
│ Bot   Side  Size   Price       P&L             │
│ MACD  BUY   $50    68234.10    —               │
│ RSI   SELL  $50    3521.44     +$2.10          │
└────────────────────────────────────────────────┘
```

Refreshes every 2 seconds.

---

## Project Structure

```
├── main.py                  Entry point — routes CLI commands
├── config.py                All parameters (edit here to tune)
├── backtest.py              Event-driven historical backtester
├── live_trader.py           Async live trading loop
├── risk_manager.py          Global risk enforcement gate
├── dashboard.py             Rich terminal dashboard
├── .env.example             API key template (copy to .env)
├── requirements.txt         Python dependencies
│
├── exchange/
│   └── binance_client.py    Binance REST API wrapper
│
├── strategies/
│   ├── base_strategy.py     Abstract base class (Signal / Trade dataclasses)
│   ├── macd_strategy.py     MACD EMA crossover bot
│   ├── rsi_vwap_strategy.py RSI oversold/overbought + VWAP filter bot
│   └── cvd_strategy.py      Cumulative Volume Delta divergence bot
│
└── logs/
    └── live_trader.log      Runtime log (auto-created, not in git)
```

---

## Configuration

All tunable parameters are in `config.py`. You never need to touch strategy files directly.

### Trading Universe

```python
SYMBOLS   = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
TIMEFRAME = "5m"
```

### Risk Controls

```python
RISK = {
    "max_risk_per_trade_pct": 1.0,    # Max 1% of account per trade
    "max_open_positions":     3,       # Max 3 concurrent positions (across all bots)
    "max_daily_drawdown_pct": 5.0,    # Auto-halt all bots if daily loss hits 5%
    "default_stop_loss_pct":  2.0,    # SL = entry price ± 2%
    "default_take_profit_pct": 4.0,   # TP = entry price ± 4%  (2:1 R/R)
}
```

### Strategy Parameters

```python
MACD_PARAMS = {
    "fast": 3, "slow": 15, "signal": 3,  # EMA periods
    "min_size_usd": 5,                    # Weak signal trade size
    "max_size_usd": 50,                   # Strong signal trade size
}

RSI_VWAP_PARAMS = {
    "rsi_period": 14,
    "rsi_oversold": 30, "rsi_overbought": 70,
    "vwap_period": 20,
    "max_size_usd": 50,
}

CVD_PARAMS = {
    "lookback": 20,                 # Bars to look back for divergence
    "divergence_pct": 0.5,          # Minimum divergence threshold (%)
    "max_size_usd": 50,
}
```

### Backtest Date Range

```python
BACKTEST = {
    "start": "2024-01-01",
    "end":   "2024-12-31",
    "initial_capital": 1000.0,
    "fee_pct": 0.075,       # Binance standard fee
    "slippage_pct": 0.05,
}
```

---

## Strategy Details

### Bot 1: MACD Momentum (3/15/3)

Detects momentum shifts using EMA crossovers.

- **Buy signal:** MACD line crosses **above** signal line
- **Sell signal:** MACD line crosses **below** signal line
- **Size boost:** Larger position when the cross happens below/above the zero line (stronger momentum confirmation)
- **Best in:** Trending markets (strong directional moves)

### Bot 2: RSI + VWAP Reversal

Counter-trend bot that fades overextended moves.

- **Buy signal:** RSI < 30 (oversold) AND price < VWAP AND RSI is turning up
- **Sell signal:** RSI > 70 (overbought) AND price > VWAP AND RSI is turning down
- **Filter:** The "turning" condition avoids catching a knife — only enters when momentum is already reversing
- **Best in:** Sideways / ranging markets

### Bot 3: CVD Divergence

Tracks the delta between buy and sell volume (Cumulative Volume Delta).

- **Buy signal:** Price near recent low BUT buy pressure (CVD) is NOT at a new low → buyers defending
- **Sell signal:** Price near recent high BUT sell pressure (CVD) is not at a new high → sellers absorbing
- **Best in:** Pre-breakout setups, hidden accumulation/distribution zones

---

## Risk Management

Every trade passes through `RiskManager.approve()` before execution:

```
1. Is the system halted? (daily loss limit hit) → reject
2. Are max open positions reached?              → reject
3. Has daily drawdown exceeded 5%?              → halt + reject
4. Does trade size exceed 1% of equity?         → reject
5. All checks pass                              → approved
```

The daily halt **auto-resets at UTC 00:00** each day.

---

## Going Live (Real Money)

> Only do this after extensive testnet validation.

1. Create a **live API key** on [binance.com](https://www.binance.com) with **only Spot Trading permission** (no withdrawal permission)
2. Update `.env`:
   ```
   BINANCE_API_KEY=your_live_api_key
   BINANCE_API_SECRET=your_live_api_secret
   TESTNET=false
   ```
3. Consider reducing `max_size_usd` values in `config.py` for initial live runs
4. Monitor `logs/live_trader.log` closely

---

## Frequently Asked Questions

**Q: Do I need a paid Binance subscription?**
A: No. A free account works. Testnet requires only a GitHub login.

**Q: Can I add more symbols (e.g., BNBUSDT)?**
A: Yes. Add the symbol string to `SYMBOLS` in `config.py`.

**Q: Can I add my own strategy?**
A: Yes. Subclass `BaseStrategy` in `strategies/base_strategy.py`, implement `generate_signal(df)`, and add your class to `LiveTrader` in `live_trader.py`.

**Q: Why does the backtest take so long?**
A: Binance API has rate limits. Fetching a full year of 5m data for 3 symbols requires many API calls.

**Q: The bot places no trades — why?**
A: Common causes: (1) `max_size_usd` in config exceeds 1% of your testnet equity — reduce sizes or increase testnet balance; (2) Market conditions don't match strategy signals.

---

## Disclaimer

> **This software is for educational purposes only.**
>
> - Cryptocurrency trading involves significant financial risk.
> - Past backtest results do NOT guarantee future performance.
> - Always run on testnet first. Validate thoroughly before using real funds.
> - Never trade with money you cannot afford to lose entirely.
> - The authors take no responsibility for financial losses.

---

## License

MIT License — free to use, modify, and distribute.
