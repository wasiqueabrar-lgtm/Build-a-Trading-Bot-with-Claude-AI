"""engine.py - one decision pass, shared by the backtester
and the live bot (so tests match reality)."""
from strategy import make_signal, market_up


def plan_orders(bars, cfg, equity, cash, held, halt,
                analyst, risk):
    """Return (orders, notes).

    orders: list of (action, symbol, qty, stop)
    notes : one dict per symbol, for the journal
    """
    ref = bars.get("SPY")
    if ref is None:
        ref = next(iter(bars.values()))
    up = market_up(ref)
    orders, notes = [], []
    planned, n_open = 0.0, len(held)
    for sym, df in bars.items():
        sig = make_signal(sym, df, cfg, sym in held)
        note = {"symbol": sym, "action": sig.action,
                "reason": sig.reason, "price": sig.price}
        if sig.action == "SELL":
            orders.append(("SELL", sym, 0, 0.0))
        elif sig.action == "BUY" and halt:
            note["blocked"] = halt
        elif sig.action == "BUY":
            d = risk.size_buy(sig, equity,
                              cash - planned, n_open)
            note["risk"] = d.why
            if d.ok and _approved(analyst, sig, df, n_open,
                                  up, cfg, note):
                orders.append(("BUY", sym, d.qty, d.stop))
                planned += d.qty * sig.price
                n_open += 1
        notes.append(note)
    return orders, notes


def _approved(analyst, sig, df, n_open, up, cfg, note):
    if analyst is None:
        return True
    ctx = {"n_open": n_open, "market_up": up,
           "recent": [round(x, 2) for x in
                      df["close"].tail(10)]}
    v = analyst.review(sig, ctx)
    note["claude"] = f"{v.approve} {v.confidence}: {v.reason}"
    return v.approve and v.confidence >= cfg.min_confidence
