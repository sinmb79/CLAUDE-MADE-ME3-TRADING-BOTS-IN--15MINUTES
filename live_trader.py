# ============================================================
#  live_trader.py  —  Live trading loop (async polling)
# ============================================================
import asyncio
import time
import uuid
import logging
from datetime import datetime
from strategies import MACDStrategy, RSIVWAPStrategy, CVDStrategy
from exchange import BinanceClient
from risk_manager import RiskManager
from config import SYMBOLS, TIMEFRAME, RISK

logging.basicConfig(
    filename="logs/live_trader.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)


class LiveBot:
    """Wraps one strategy + tracks its open position."""

    def __init__(self, strategy, client: BinanceClient, rm: RiskManager):
        self.strategy = strategy
        self.client   = client
        self.rm       = rm
        self.position: dict | None = None   # {symbol, side, qty, entry, sl, tp, order_id}
        self.recent_executions: list[dict] = []

    async def tick(self, symbol: str):
        df  = self.client.get_klines(symbol, TIMEFRAME, limit=100)
        sig = self.strategy.generate_signal(df)

        # ── Exit check ────────────────────────────────────────
        if self.position and self.position["symbol"] == symbol:
            price = self.client.get_price(symbol)
            pos   = self.position
            exit_side = "SELL" if pos["side"] == "BUY" else "BUY"
            hit_sl = (pos["side"] == "BUY"  and price <= pos["sl"]) or \
                     (pos["side"] == "SELL" and price >= pos["sl"])
            hit_tp = (pos["side"] == "BUY"  and price >= pos["tp"]) or \
                     (pos["side"] == "SELL" and price <= pos["tp"])

            if hit_sl or hit_tp:
                reason = "SL" if hit_sl else "TP"
                try:
                    order = self.client.place_market_order(symbol, exit_side, pos["qty"])
                    fill_price = float(order.get("fills", [{}])[0].get("price", price))
                    if pos["side"] == "BUY":
                        pnl = pos["qty"] * pos["entry_usd"] * (fill_price - pos["entry"]) / pos["entry"]
                    else:
                        pnl = pos["qty"] * pos["entry_usd"] * (pos["entry"] - fill_price) / pos["entry"]

                    self.rm.record_pnl(pnl)
                    self.rm.position_closed()
                    tx = order.get("orderId", str(uuid.uuid4())[:8])

                    exec_rec = {
                        "bot":   self.strategy.name,
                        "tx":    f"0x{tx}"[:18] + "...",
                        "side":  exit_side,
                        "size":  f"${pos['entry_usd']:.0f}",
                        "price": f"{fill_price:.4f}",
                        "pnl":   pnl,
                        "time":  datetime.utcnow(),
                    }
                    self.recent_executions.insert(0, exec_rec)
                    if len(self.recent_executions) > 50:
                        self.recent_executions.pop()

                    log.info(f"EXIT {symbol} {reason} pnl={pnl:+.2f}")
                    self.position = None
                except Exception as e:
                    log.error(f"Exit order failed: {e}")

        # ── Entry ─────────────────────────────────────────────
        if self.position is None and sig.side != "NONE":
            approved, msg = self.rm.approve(sig.size_usd, symbol)
            if not approved:
                log.warning(f"Risk rejected {self.strategy.name} {symbol}: {msg}")
                return

            price = self.client.get_price(symbol)
            qty   = round(sig.size_usd / price, 6)

            try:
                order = self.client.place_market_order(symbol, sig.side, qty)
                fill_price = float(order.get("fills", [{}])[0].get("price", price))
                self.rm.position_opened()

                self.position = {
                    "symbol":    symbol,
                    "side":      sig.side,
                    "qty":       qty,
                    "entry":     fill_price,
                    "entry_usd": sig.size_usd,
                    "sl":        sig.stop_loss,
                    "tp":        sig.take_profit,
                    "order_id":  order.get("orderId"),
                }
                tx = order.get("orderId", str(uuid.uuid4())[:8])
                exec_rec = {
                    "bot":   self.strategy.name,
                    "tx":    f"0x{tx}"[:18] + "...",
                    "side":  sig.side,
                    "size":  f"${sig.size_usd:.0f}",
                    "price": f"{fill_price:.4f}",
                    "pnl":   None,
                    "time":  datetime.utcnow(),
                }
                self.recent_executions.insert(0, exec_rec)
                if len(self.recent_executions) > 50:
                    self.recent_executions.pop()

                log.info(f"ENTRY {sig.side} {symbol} {sig.size_usd}$ @ {fill_price} [{sig.reason}]")
            except Exception as e:
                log.error(f"Entry order failed: {e}")


class LiveTrader:
    """Orchestrates all bots across all symbols."""

    def __init__(self, initial_equity: float):
        self.client = BinanceClient()
        self.rm     = RiskManager(initial_equity)
        self.bots   = [
            LiveBot(MACDStrategy(),    self.client, self.rm),
            LiveBot(RSIVWAPStrategy(), self.client, self.rm),
            LiveBot(CVDStrategy(),     self.client, self.rm),
        ]

    async def run(self, interval_sec: int = 30):
        print(f"[LiveTrader] Started — Testnet={__import__('config').TESTNET}")
        print(f"  Bots: {[b.strategy.name for b in self.bots]}")
        print(f"  Symbols: {SYMBOLS}")

        while True:
            for symbol in SYMBOLS:
                for bot in self.bots:
                    try:
                        await bot.tick(symbol)
                    except Exception as e:
                        log.error(f"{bot.strategy.name} {symbol} tick error: {e}")
                await asyncio.sleep(0.5)   # small delay between symbols

            if self.rm.state.halted:
                print(f"[HALT] {self.rm.state.halt_reason}")
                log.critical(f"HALTED: {self.rm.state.halt_reason}")
                break

            await asyncio.sleep(interval_sec)


if __name__ == "__main__":
    import asyncio
    balance = 1000.0   # override with actual account balance

    try:
        client  = BinanceClient()
        bal     = client.get_account_balance()
        balance = bal.get("USDT", balance)
        print(f"Account USDT balance: ${balance:.2f}")
    except Exception as e:
        print(f"Could not fetch balance ({e}), using ${balance}")

    trader = LiveTrader(initial_equity=balance)
    asyncio.run(trader.run(interval_sec=30))
