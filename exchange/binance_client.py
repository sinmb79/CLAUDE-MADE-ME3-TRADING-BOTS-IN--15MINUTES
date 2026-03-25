# ============================================================
#  exchange/binance_client.py
# ============================================================
import time
import hashlib
import hmac
import uuid
import requests
import pandas as pd
from urllib.parse import urlencode
from config import BINANCE_API_KEY, BINANCE_API_SECRET, TESTNET, TIMEFRAME


BASE_URL      = "https://testnet.binance.vision/api" if TESTNET else "https://api.binance.com/api"
BASE_FUTURES  = "https://testnet.binancefuture.com"  if TESTNET else "https://fapi.binance.com"


class BinanceClient:
    def __init__(self):
        self.key    = BINANCE_API_KEY
        self.secret = BINANCE_API_SECRET
        self.base   = BASE_URL
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.key})

    # ── Signed request ───────────────────────────────────────
    def _sign(self, params: dict) -> dict:
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        sig   = hmac.new(self.secret.encode(), query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = sig
        return params

    def _get(self, endpoint: str, params: dict = None, signed: bool = False):
        params = params or {}
        if signed:
            params = self._sign(params)
        r = self.session.get(f"{self.base}{endpoint}", params=params, timeout=10)
        r.raise_for_status()
        return r.json()

    def _post(self, endpoint: str, params: dict):
        params = self._sign(params)
        r = self.session.post(f"{self.base}{endpoint}", params=params, timeout=10)
        r.raise_for_status()
        return r.json()

    # ── Market data ──────────────────────────────────────────
    def get_klines(self, symbol: str, interval: str = TIMEFRAME,
                   limit: int = 200) -> pd.DataFrame:
        data = self._get("/v3/klines", {
            "symbol": symbol, "interval": interval, "limit": limit
        })
        df = pd.DataFrame(data, columns=[
            "open_time","open","high","low","close","volume",
            "close_time","qav","num_trades","taker_buy_vol","taker_buy_qav","ignore"
        ])
        for col in ["open","high","low","close","volume"]:
            df[col] = df[col].astype(float)
        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
        df.set_index("open_time", inplace=True)
        df["symbol"] = symbol
        return df[["open","high","low","close","volume","symbol"]]

    def get_price(self, symbol: str) -> float:
        data = self._get("/v3/ticker/price", {"symbol": symbol})
        return float(data["price"])

    def get_account_balance(self) -> dict:
        data = self._get("/v3/account", signed=True)
        return {b["asset"]: float(b["free"]) for b in data["balances"] if float(b["free"]) > 0}

    # ── Orders ───────────────────────────────────────────────
    def place_market_order(self, symbol: str, side: str,
                           quantity: float) -> dict:
        """side: BUY | SELL"""
        return self._post("/v3/order", {
            "symbol":   symbol,
            "side":     side,
            "type":     "MARKET",
            "quantity": f"{quantity:.6f}",
        })

    def place_limit_order(self, symbol: str, side: str,
                          quantity: float, price: float) -> dict:
        return self._post("/v3/order", {
            "symbol":    symbol,
            "side":      side,
            "type":      "LIMIT",
            "timeInForce": "GTC",
            "quantity":  f"{quantity:.6f}",
            "price":     f"{price:.4f}",
        })

    def place_oco_order(self, symbol: str, side: str, quantity: float,
                        price: float, stop_price: float,
                        stop_limit_price: float) -> dict:
        """One-Cancels-Other: take-profit + stop-loss in one call."""
        return self._post("/v3/order/oco", {
            "symbol":            symbol,
            "side":              side,
            "quantity":          f"{quantity:.6f}",
            "price":             f"{price:.4f}",
            "stopPrice":         f"{stop_price:.4f}",
            "stopLimitPrice":    f"{stop_limit_price:.4f}",
            "stopLimitTimeInForce": "GTC",
        })

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        return self._post("/v3/order/cancel", {"symbol": symbol, "orderId": order_id})

    def get_open_orders(self, symbol: str = "") -> list:
        params = {"symbol": symbol} if symbol else {}
        return self._get("/v3/openOrders", params, signed=True)

    # ── Historical klines (for backtest) ─────────────────────
    def get_historical_klines(self, symbol: str, interval: str,
                               start_str: str, end_str: str) -> pd.DataFrame:
        import time as t
        from datetime import datetime

        start_ms = int(datetime.strptime(start_str, "%Y-%m-%d").timestamp() * 1000)
        end_ms   = int(datetime.strptime(end_str,   "%Y-%m-%d").timestamp() * 1000)
        frames   = []

        while start_ms < end_ms:
            data = self._get("/v3/klines", {
                "symbol": symbol, "interval": interval,
                "startTime": start_ms, "endTime": end_ms, "limit": 1000
            })
            if not data:
                break
            frames.extend(data)
            start_ms = data[-1][0] + 1
            t.sleep(0.1)   # rate limit

        df = pd.DataFrame(frames, columns=[
            "open_time","open","high","low","close","volume",
            "close_time","qav","num_trades","taker_buy_vol","taker_buy_qav","ignore"
        ])
        for col in ["open","high","low","close","volume"]:
            df[col] = df[col].astype(float)
        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
        df.set_index("open_time", inplace=True)
        df["symbol"] = symbol
        return df[["open","high","low","close","volume","symbol"]]
