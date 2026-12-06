"""config.py - every setting lives here."""
import os
from dataclasses import dataclass, field

try:                        # optional: reads a .env file
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass
class Config:
    # --- what to trade ---
    symbols: list = field(
        default_factory=lambda: ["SPY", "QQQ", "IWM", "DIA"])

    # --- strategy ---
    fast: int = 20            # fast average, in days
    slow: int = 50            # slow average, in days
    rsi_len: int = 14
    rsi_max_buy: float = 70.0 # no buying above this RSI
    atr_len: int = 14
    atr_stop_mult: float = 2.0  # stop = price - 2 x ATR
    cross_window: int = 3     # a cross stays "fresh" 3 days

    # --- risk rules (Claude can never override these) ---
    risk_per_trade: float = 0.01    # risk 1% of equity
    max_position_pct: float = 0.25  # max 25% in one stock
    max_open: int = 3               # max 3 positions
    min_cash_pct: float = 0.10      # keep 10% in cash
    daily_loss_limit: float = 0.02  # halt day at -2%
    max_drawdown_halt: float = 0.10 # halt at -10% from peak

    # --- Claude ---
    use_claude: bool = True
    model: str = "claude-sonnet-5-5"  # see current docs
    min_confidence: int = 60

    # --- simulation ---
    start_cash: float = 10_000.0
    slippage_pct: float = 0.0005    # 0.05% worse fills
    commission: float = 0.0         # dollars per trade

    # --- safety switches ---
    live: bool = False          # False = paper or simulation
    min_paper_days: int = 30    # paper days before live
    stop_file: str = "STOP"     # create it to halt the bot


def load_config():
    """Read a few overrides from environment variables."""
    cfg = Config()
    syms = os.getenv("BOT_SYMBOLS")
    if syms:
        cfg.symbols = [s.strip().upper()
                       for s in syms.split(",")]
    return cfg
