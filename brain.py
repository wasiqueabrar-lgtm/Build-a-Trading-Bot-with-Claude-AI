"""brain.py - Claude as a cautious second opinion."""
import json
from dataclasses import dataclass

SYSTEM = (
    "You are a cautious risk reviewer for a small, "
    "rule-based trading bot. You only see the numbers "
    "you are given. Never invent prices or news. If "
    "anything looks odd, say no. Reply with JSON only: "
    '{"approve": true or false, "confidence": 0-100, '
    '"reason": "one short sentence"}'
)


@dataclass
class Verdict:
    approve: bool
    confidence: int
    reason: str


def parse_verdict(text):
    """Turn a reply into a Verdict. On any doubt: say no."""
    try:
        start = text.index("{")
        end = text.rindex("}") + 1
        data = json.loads(text[start:end])
        ok = data["approve"]
        if not isinstance(ok, bool):
            raise ValueError("approve must be true/false")
        conf = max(0, min(100, int(data["confidence"])))
        return Verdict(ok, conf, str(data["reason"])[:200])
    except Exception as err:
        return Verdict(False, 0, f"bad reply: {err}")


def build_prompt(sig, ctx):
    """Describe the trade idea in plain text."""
    lines = [
        f"Symbol: {sig.symbol}",
        f"Idea: {sig.action} ({sig.reason})",
        f"Last close: {sig.price:.2f}",
        f"RSI(14): {sig.rsi:.1f}",
        f"ATR(14): {sig.atr:.2f}",
        f"Open positions: {ctx['n_open']}",
        f"Last 10 closes: {ctx['recent']}",
        f"Market above 200-day average: {ctx['market_up']}",
    ]
    return "\n".join(lines)


class ClaudeAnalyst:
    """Asks Claude to review a BUY idea. Can only say no."""

    def __init__(self, cfg):
        import anthropic     # pip install anthropic
        self.client = anthropic.Anthropic()
        self.cfg = cfg

    def review(self, sig, ctx):
        try:
            msg = self.client.messages.create(
                model=self.cfg.model,
                max_tokens=300,
                system=SYSTEM,
                messages=[{
                    "role": "user",
                    "content": build_prompt(sig, ctx)}],
            )
            return parse_verdict(msg.content[0].text)
        except Exception as err:
            return Verdict(False, 0, f"api error: {err}")


class OfflineAnalyst:
    """Free stand-in: yes only in an up-trending market."""

    def review(self, sig, ctx):
        if ctx["market_up"]:
            return Verdict(True, 100, "market trend is up")
        return Verdict(False, 100, "market trend is down")
