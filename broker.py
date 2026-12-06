"""broker.py - where orders go.

SimBroker    : pretend broker (no internet, no money).
AlpacaBroker : real broker API (paper mode by default).
Both offer the same methods, so the bot never cares which.
"""
import os


class SimBroker:
    def __init__(self, cfg):
        self.cfg = cfg
        self._cash = cfg.start_cash
        self.pos = {}       # symbol -> position details
        self.prices = {}    # symbol -> latest price
        self.trades = []    # finished trades
        self.today = None

    # ----- reading the account -----
    def equity(self):
        total = self._cash
        for sym, p in self.pos.items():
            px = self.prices.get(sym, p["entry"])
            total += p["qty"] * px
        return total

    def cash(self):
        return self._cash

    def positions(self):
        return {s: p["qty"] for s, p in self.pos.items()}

    # ----- simulation helpers -----
    def set_prices(self, prices, day=None):
        self.prices.update(prices)
        self.today = day

    def apply_stops(self, today_bars):
        """Stops trigger during the day (gap-aware)."""
        for sym in list(self.pos):
            row = today_bars.get(sym)
            if row is None:
                continue
            stop = self.pos[sym]["stop"]
            if row["open"] <= stop:
                self._close(sym, row["open"], "stop")
            elif row["low"] <= stop:
                self._close(sym, stop, "stop")

    # ----- orders -----
    def buy(self, symbol, qty, stop):
        c = self.cfg
        fill = self.prices[symbol] * (1 + c.slippage_pct)
        cost = fill * qty + c.commission
        if cost > self._cash:
            raise ValueError("not enough cash")
        self._cash -= cost
        self.pos[symbol] = {"qty": qty, "stop": stop,
                            "entry": fill, "cost": cost,
                            "date": self.today}

    def sell(self, symbol):
        if symbol in self.pos:
            self._close(symbol, self.prices[symbol], "signal")

    def _close(self, symbol, price, why):
        c = self.cfg
        p = self.pos.pop(symbol)
        fill = price * (1 - c.slippage_pct)
        proceeds = fill * p["qty"] - c.commission
        self._cash += proceeds
        self.trades.append({
            "symbol": symbol, "qty": p["qty"],
            "entry_date": p["date"], "exit_date": self.today,
            "entry": round(p["entry"], 2),
            "exit": round(fill, 2),
            "pnl": round(proceeds - p["cost"], 2),
            "why": why,
        })


class AlpacaBroker:
    """Talks to Alpaca. paper=True unless cfg.live is True."""

    def __init__(self, cfg):
        from alpaca.trading.client import TradingClient
        key = os.environ["ALPACA_KEY"]
        secret = os.environ["ALPACA_SECRET"]
        self.cfg = cfg
        self.api = TradingClient(key, secret,
                                 paper=not cfg.live)

    def equity(self):
        return float(self.api.get_account().equity)

    def cash(self):
        return float(self.api.get_account().cash)

    def positions(self):
        found = self.api.get_all_positions()
        return {p.symbol: int(float(p.qty)) for p in found}

    def buy(self, symbol, qty, stop):
        """Market buy with a stop-loss attached (OTO)."""
        from alpaca.trading.requests import (
            MarketOrderRequest, StopLossRequest)
        from alpaca.trading.enums import (
            OrderSide, TimeInForce, OrderClass)
        order = MarketOrderRequest(
            symbol=symbol, qty=qty, side=OrderSide.BUY,
            time_in_force=TimeInForce.GTC,
            order_class=OrderClass.OTO,
            stop_loss=StopLossRequest(stop_price=stop),
        )
        return self.api.submit_order(order_data=order)

    def sell(self, symbol):
        """Cancel the stop first, then close the position."""
        from alpaca.trading.requests import GetOrdersRequest
        from alpaca.trading.enums import QueryOrderStatus
        query = GetOrdersRequest(
            status=QueryOrderStatus.OPEN, symbols=[symbol])
        for order in self.api.get_orders(filter=query):
            self.api.cancel_order_by_id(order.id)
        return self.api.close_position(symbol)
