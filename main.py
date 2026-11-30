# BTC 24h race bot — slow EMA crossover (60/180) on CBBTC 1-minute bars.
# Buys the full cash balance when the fast EMA crosses above the slow EMA
# and sells the whole position when it crosses back below. Deterministic:
# every decision is a pure function of the closes in the hello/batch stream.
# No clock, no network, no files, no randomness.

"""Slow EMA crossover bot for CBBTC, long only.

The hello seeds the run; on each batch the newly closed bar updates a fast and a
slow EMA of the close. A cross up sends a buy order for all cash, a cross down
sends a sell order for the whole position; otherwise no orders are sent.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars


class SlowEmaCross:
    SYMBOL = "CBBTC"
    FAST = 60
    SLOW = 180
    # READY_BARS = 181: the slow EMA needs 180 bars to warm up, plus one
    # more bar so the first cross can be evaluated against a previous value.
    READY_BARS = 181
    MIN_CASH = 1_000_000
    SLIPPAGE_BPS = 100

    def __init__(self):
        self.fast = None
        self.slow = None
        self.bars_seen = 0

    def on_batch(self, state, batch):
        orders = []
        for bar in batch["bars"]:
            if bar["symbol"] != self.SYMBOL:
                continue
            orders = self._on_bar(state, int(bar["c"]))
            if orders:
                break
        return orders

    def _on_bar(self, state, close):
        prev_fast, prev_slow = self.fast, self.slow
        if prev_fast is None:
            self.fast = self.slow = float(close)
        else:
            a_fast = 2.0 / (self.FAST + 1)
            a_slow = 2.0 / (self.SLOW + 1)
            self.fast = close * a_fast + self.fast * (1.0 - a_fast)
            self.slow = close * a_slow + self.slow * (1.0 - a_slow)
        self.bars_seen += 1

        if state.warming_up or self.bars_seen < self.READY_BARS:
            return []

        held = state.positions.get(self.SYMBOL)
        if prev_fast <= prev_slow and self.fast > self.slow:
            if held is None and state.cash >= self.MIN_CASH:
                # Defensive guard: never send a buy below the harness minimum notional.
                # On valid input the buy is sized from state.cash (always >= $1,000 at
                # the first trade), so this never triggers; it only guards a malformed
                # account state from producing a rejected order.
                min_notional = int(state.hello["fees"]["min_notional_quote_units"])
                if state.cash < min_notional:
                    return []
                return [{
                    "side": "buy",
                    "symbol": self.SYMBOL,
                    "notional_quote_units": state.cash,
                    "max_slippage_bps": self.SLIPPAGE_BPS,
                }]
        elif prev_fast > prev_slow and self.fast <= self.slow:
            if held is not None:
                return [{
                    "side": "sell",
                    "symbol": self.SYMBOL,
                    "qty": held.qty,
                    "max_slippage_bps": self.SLIPPAGE_BPS,
                }]
        return []


makefun_bars.run(SlowEmaCross().on_batch)
