"""Trend-rider BTC bot for make.fun bounty btc-race-24h-20261201-1800.

Original strategy, written for this competition. Long only, one asset (CBBTC),
one position at a time, all-integer math so two runs on the same bars produce
the same orders byte for byte.

Idea: 1-minute cbBTC bars carry about 7 bps of noise a minute, while a
full-size round trip costs about 26-40 bps in fees, slippage and pool impact.
So the bot trades rarely, only with a trend behind it, and sizes every entry
at the full cash balance (a smaller size would pay the same fixed bps costs
on less upside):

  - Entry, on the bar where the 30-bar mean of closes crosses above the
    120-bar mean, and only while the close also sits above its 240-bar mean
    (a 4-hour trend filter). The second condition is what keeps the bot out
    of counter-trend bounces in a falling market: there the close spends most
    of its time under its 4-hour mean, so the bot stays in cash.
  - Exit, the whole position: the 30-bar mean crosses back under the 120-bar
    mean, or the close falls 1% under the highest close since entry (a
    trailing stop), or the position is worth 5% under its cost (a hard stop).

No network, no wall clock, no files outside the repository, no randomness:
every decision is a pure function of the bars and the account the harness
sent. Orders fill at the next bar's open, so the bot never assumes the
decision bar's close is its fill price. While the harness is warming up
(hello.warmup_bars) it sends no orders.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"

# Strategy parameters: round numbers, picked for robustness across trend
# shapes rather than fitted to one window's wiggles.
FAST_N = 30            # fast mean, bars
SLOW_N = 120           # slow mean, bars
TREND_N = 240          # trend filter: close above its mean over this many bars
TRAIL_BPS = 100        # trailing stop: exit 1% under the peak close since entry
HARD_STOP_BPS = 500    # exit when the position is worth 5% under its cost
MAX_SLIPPAGE_BPS = 100  # 1% past the close the order was decided on


class TrendRider:
    """SMA-cross rider with a 4-hour trend gate. Integer math only."""

    def __init__(self, fast_n=FAST_N, slow_n=SLOW_N, trend_n=TREND_N,
                 trail_bps=TRAIL_BPS, hard_stop_bps=HARD_STOP_BPS):
        self.fast_n = fast_n
        self.slow_n = slow_n
        self.trend_n = trend_n
        self.trail_bps = trail_bps
        self.hard_stop_bps = hard_stop_bps
        self.closes = []
        self.peak = None  # highest close since the current entry

    def _sum(self, n, end=None):
        """Sum of the last n closes (end counts back from the end, 0 = latest)."""
        closes = self.closes if end is None else self.closes[:len(self.closes) - end]
        if len(closes) < n:
            return None
        return sum(closes[-n:])

    def decide(self, state, batch):
        fresh = False
        for bar in batch["bars"]:
            if bar["symbol"] == SYMBOL:
                self.closes.append(int(bar["c"]))
                fresh = True
        if not fresh or state.warming_up:
            return []

        close = self.closes[-1]
        held = state.positions.get(SYMBOL)

        fast_now = self._sum(self.fast_n)
        slow_now = self._sum(self.slow_n)
        if fast_now is None or slow_now is None:
            return []

        if held is None:
            # Entry, only on the crossing bar itself: fast mean above slow mean
            # now (fast_now / fast_n > slow_now / slow_n), at or under it on
            # the bar before, and the close above its 240-bar mean.
            if len(self.closes) < self.trend_n + 1:
                return []
            fast_prev = self._sum(self.fast_n, end=1)
            slow_prev = self._sum(self.slow_n, end=1)
            if fast_prev is None or slow_prev is None:
                return []
            cross_up = (fast_now * self.slow_n > slow_now * self.fast_n
                        and fast_prev * self.slow_n <= slow_prev * self.fast_n)
            if not cross_up:
                return []
            trend_sum = self._sum(self.trend_n)
            if trend_sum is None or close * self.trend_n <= trend_sum:
                return []
            room = state.weight_room(SYMBOL)
            spend = state.cash if state.cash < room else room
            if spend < int(state.hello["fees"]["min_notional_quote_units"]):
                return []
            self.peak = close
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": spend,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]

        # Holding: track the peak and check the exits.
        if self.peak is None or close > self.peak:
            self.peak = close
        if fast_now * self.slow_n < slow_now * self.fast_n:
            return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        if close * 10000 < self.peak * (10000 - self.trail_bps):
            return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        value = state.value(SYMBOL, held.qty)
        if value * 10000 <= held.cost * (10000 - self.hard_stop_bps):
            return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []


_STRATEGY = TrendRider()


def on_batch(state, batch):
    return _STRATEGY.decide(state, batch)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
