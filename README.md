# Claude Trader - companion code

Companion code for the book *Build a Trading Bot with Claude AI*
by Wasique Abrar.

**Educational use only. Not financial advice. Trading can lose
money, including everything you put in. No profits are promised.
Start in simulation, then paper trading. Never trade money you
cannot afford to lose.**

You may use and modify this code for your own learning.

## Quick start (no accounts needed)

    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python -m unittest              # 26 tests should pass
    python backtest.py              # backtest on FAKE data
    python seed_test.py             # same rules, 8 fake worlds
    python compare.py               # change one setting at a time
    python bot.py --sim             # one bot cycle, fake broker

## Paper trading (free broker practice account)

    cp .env.example .env            # then add your PAPER keys
    python bot.py --once

Run after the US market close. See chapters 25-29 of the book.
Live mode is locked behind several safety checks (chapter 29).

## Files

config.py  indicators.py  strategy.py  risk.py  brain.py
broker.py  data.py  fakedata.py  engine.py  backtest.py
bot.py  journal.py  notify.py  seed_test.py  compare.py
test_*.py (26 automated tests)

Third-party services (broker, AI service) change over time.
Always check their current documentation and test in paper mode.
