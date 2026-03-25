# ============================================================
#  main.py  —  Entry point
# ============================================================
"""
Usage:
    python main.py backtest          # Run backtest on all strategies
    python main.py live              # Live trading (reads .env)
    python main.py dashboard         # Live trading + terminal dashboard
"""
import sys


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "backtest"

    if mode == "backtest":
        import backtest   # runs __main__ block

    elif mode == "live":
        import asyncio
        from live_trader import LiveTrader
        from exchange import BinanceClient

        client  = BinanceClient()
        balance = client.get_account_balance().get("USDT", 1000.0)
        print(f"Starting live trader — balance: ${balance:.2f}")
        trader  = LiveTrader(initial_equity=balance)
        asyncio.run(trader.run(interval_sec=30))

    elif mode == "dashboard":
        from dashboard import LiveTrader, run_dashboard
        import asyncio, threading
        from exchange import BinanceClient

        client  = BinanceClient()
        balance = client.get_account_balance().get("USDT", 1000.0)
        trader  = LiveTrader(initial_equity=balance)

        loop = asyncio.new_event_loop()
        t    = threading.Thread(
            target=lambda: loop.run_until_complete(trader.run(30)), daemon=True)
        t.start()
        run_dashboard(trader)

    else:
        print(__doc__)


if __name__ == "__main__":
    main()
