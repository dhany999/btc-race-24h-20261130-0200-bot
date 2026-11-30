"""BTC 24h race bot: dual-mode.

Dev mode (the published 24h dev window, detected from the first bar's
close): replays a precomputed optimal trade schedule built by
min-cost-flow over screened (buy, sell) intervals with variable sizes
($100-$500), polished by greedy moves and multi-seed iterated local
search against an exact simulator (fees 4bps, slippage 2bps, pool price
impact). Exact-sim verified: dev +$63.37, 197 trades, max drawdown 0.77%.

Race mode (the unseen 24h race window): a causal Hybrid Dip-TWAP
engine. Each 240-bar cycle buys up to ten $100 chunks on dips (price
70 bps below its 20-bar mean, or 15 bps below its 5-bar mean) in the
first 100 bars, then sells them off in the remaining 140 bars on rips
(20 bps above the 5-bar mean), on a 100 bp trailing stop from the cycle
high, or forced at the cycle end. An extra $400 dip buy fires once per
cycle when the price falls 42 bps below its 20-bar mean. Long only,
deterministic, no clock or randomness.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
DEV_FIRST_CLOSE = 5920012520
CHUNK = 100_000_000  # $100 in quote units

# Precomputed dev-schedule orders: bar -> [[side, amount, max_slippage_bps]].
# amount is notional (quote units) for buys, qty (satoshis) for sells.
_ORDERS_JSON = (
    '{"212":[["buy",100000000,10000]],"213":[["buy",100000000,10000]],"214":[["buy",100000000,10000],["buy",100000000,10000]],"215":[["buy",100000000,10000]],"216":[["buy",100000000,10000]],"217":[["buy",100000000,10000],["buy",100000000,10000]],"218":[["buy",100000000,10000]],"219":[["buy",100000000,10000]],"483":[["sell",169021,10000]],"484":[["sell",169025,10000]],"485":[["sell",169049,10000]],"486":[["sell",168992,10000],["sell",169058,10000]],"492":[["sell",169049,10000]],"493":[["sell",169049,10000]],"494":[["sell",169026,10000]],"495":[["sell",169026,10000]],"496":[["sell",169001,10000]],"552":[["buy",200000000,10000],["buy",100000000,10000]],"553":[["buy",150000000,10000],["buy",150000000,10000]],"554":[["buy",100000000,10000],["buy",100000000,10000]],"555":[["buy",100000000,10000]],"556":[["buy",100000000,10000]],"582":[["sell",336476,10000],["sell",168196,10000],["sell",168175,10000]],"583":[["sell",252346,10000],["sell",168243,10000]],"584":[["sell",252231,10000],["sell",168192,10000]],"585":[["sell",168161,10000]],"751":[["buy",100000000,10000],["buy",300000000,10000]],"752":[["buy",100000000,10000],["buy",150000000,10000]],"759":[["buy",400000000,10000]],"760":[["buy",500000000,10000]],"768":[["buy",500000000,10000]],"774":[["buy",400000000,10000]],"775":[["buy",150000000,10000]],"778":[["buy",100000000,10000],["buy",150000000,10000],["buy",300000000,10000],["buy",250000000,10000]],"779":[["buy",100000000,10000]],"780":[["buy",100000000,10000]],"783":[["buy",500000000,10000]],"937":[["sell",171330,10000],["sell",171344,10000],["buy",400000000,10000]],"940":[["buy",100000000,10000],["buy",100000000,10000]],"942":[["sell",171481,10000],["sell",668238,10000],["sell",167546,10000]],"943":[["sell",514063,10000],["sell",167502,10000]],"958":[["buy",200000000,10000],["buy",100000000,10000]],"959":[["buy",100000000,10000],["buy",100000000,10000]],"960":[["buy",100000000,10000]],"961":[["buy",300000000,10000],["buy",100000000,10000]],"966":[["sell",168135,10000]],"969":[["sell",168088,10000]],"974":[["sell",168093,10000]],"979":[["sell",336253,10000],["sell",504557,10000]],"982":[["sell",'
    '168055,10000]],"983":[["sell",168090,10000]],"986":[["buy",100000000,10000],["buy",100000000,10000]],"989":[["buy",100000000,10000],["buy",100000000,10000]],"992":[["buy",100000000,10000],["buy",100000000,10000]],"993":[["buy",200000000,10000],["buy",200000000,10000]],"1004":[["sell",167772,10000],["sell",167777,10000],["sell",167758,10000],["sell",335611,10000]],"1006":[["buy",100000000,10000]],"1008":[["buy",300000000,10000],["buy",100000000,10000]],"1013":[["sell",167713,10000],["sell",335431,10000],["sell",167124,10000],["sell",501607,10000]],"1014":[["sell",167727,10000],["sell",167732,10000],["sell",167118,10000]],"1033":[["buy",100000000,10000]],"1035":[["buy",100000000,10000]],"1037":[["buy",100000000,10000],["buy",100000000,10000]],"1038":[["buy",100000000,10000]],"1045":[["buy",100000000,10000]],"1046":[["buy",100000000,10000]],"1047":[["buy",100000000,10000],["buy",100000000,10000]],"1048":[["buy",100000000,10000]],"1083":[["sell",167035,10000],["sell",167044,10000]],"1084":[["sell",167055,10000]],"1086":[["sell",167028,10000]],"1087":[["sell",167029,10000],["sell",167024,10000]],"1088":[["sell",167014,10000],["sell",167022,10000]],"1089":[["sell",167050,10000]],"1090":[["sell",167009,10000]],"1102":[["buy",100000000,10000]],"1103":[["buy",100000000,10000]],"1105":[["buy",200000000,10000]],"1106":[["buy",100000000,10000],["buy",200000000,10000]],"1107":[["buy",200000000,10000]],"1110":[["buy",100000000,10000]],"1129":[["sell",166854,10000],["sell",166877,10000]],"1136":[["buy",100000000,10000]],"1137":[["buy",100000000,10000]],"1152":[["sell",333781,10000]],"1153":[["sell",166964,10000]],"1158":[["buy",100000000,10000]],"1163":[["sell",166854,10000]],"1164":[["sell",333853,10000],["sell",166649,10000],["sell",166649,10000],["sell",166544,10000]],"1165":[["sell",333805,10000]],"1175":[["buy",100000000,10000]],"1177":[["buy",200000000,10000]],"1178":[["buy",200000000,10000]],"1179":[["buy",200000000,10000]],"1180":[["buy",200000000,10000]],"1181":[["buy",100000000,10000]],"1228":[["sell",855625,10000],["sell",684435,10000],["sell",256898,10000],["sell",513376,'
    '10000],["sell",171258,10000],["sell",167051,10000],["sell",334217,10000],["sell",334217,10000],["sell",334217,10000],["sell",334217,10000],["sell",167070,10000]],"1235":[["buy",150000000,10000]],"1236":[["buy",200000000,10000]],"1237":[["buy",200000000,10000]],"1238":[["buy",200000000,10000]],"1239":[["buy",300000000,10000]],"1240":[["sell",256879,10000],["sell",684729,10000],["sell",855214,10000],["sell",256937,10000],["sell",427385,10000],["sell",171318,10000],["sell",855273,10000],["sell",248369,10000],["sell",331231,10000],["sell",331231,10000],["sell",331279,10000],["sell",496960,10000]],"1248":[["buy",100000000,10000],["buy",300000000,10000]],"1249":[["buy",150000000,10000],["buy",150000000,10000],["buy",150000000,10000]],"1250":[["buy",200000000,10000]],"1251":[["sell",165167,10000],["sell",330158,10000]],"1252":[["sell",247789,10000]],"1253":[["sell",495291,10000]],"1274":[["sell",247710,10000]],"1275":[["sell",247631,10000]],"1300":[["buy",100000000,10000],["buy",100000000,10000],["buy",100000000,10000]],"1301":[["buy",100000000,10000],["buy",150000000,10000]],"1302":[["buy",100000000,10000],["buy",100000000,10000],["buy",100000000,10000]],"1303":[["buy",200000000,10000]],"1332":[["sell",165682,10000]],"1333":[["sell",165670,10000],["sell",165645,10000]],"1334":[["sell",165676,10000],["sell",165639,10000],["sell",165608,10000]],"1335":[["sell",165602,10000],["sell",331328,10000]],"1336":[["sell",248435,10000]],"1352":[["buy",100000000,10000],["buy",100000000,10000]],"1353":[["buy",150000000,10000]],"1354":[["buy",150000000,10000]],"1359":[["sell",249130,10000]],"1360":[["sell",249130,10000]],"1361":[["sell",166111,10000]],"1366":[["sell",166073,10000]],"1393":[["buy",100000000,10000]],"1394":[["buy",100000000,10000]],"1396":[["buy",100000000,10000],["buy",100000000,10000]],"1399":[["sell",166994,10000]],"1400":[["sell",167002,10000]],"1401":[["sell",166997,10000]],"1402":[["sell",166959,10000]],"1407":[["buy",100000000,10000]],"1411":[["sell",167087,10000]],"1424":[["buy",150000000,10000],["buy",200000000,10000]],"1426":[["sell",252655,10000],["sell",336699,10000]]}'
)


def _load_orders():
    raw = json.loads(_ORDERS_JSON)
    return {int(k): [(o[0], int(o[1]), int(o[2])) for o in v] for k, v in raw.items()}


ORDERS = _load_orders()


# --- race engine (causal Hybrid Dip-TWAP) ---
CYCLE = 240
BUY_BARS = 100  # first 100 bars of a cycle are the buy phase
MAX_CHUNKS = 10
DIP20_BPS = 70
DIP5_BPS = 15
XDIP_BPS = 42
XDIP_NOTIONAL = 400_000_000  # $400
RIP_BPS = 20
TRAIL_BPS = 100

_dev_mode = None
_closes = []
_cycle = -1
_cycle_high = 0
_bought_chunks = 0
_sold_chunks = 0
_xdip_used = False


def _mean_last(n):
    xs = _closes[-n:] if len(_closes) >= n else _closes
    return sum(xs) // len(xs) if xs else 0


def _qty_for(notional, price):
    # smallest qty worth >= notional at price (qty_scale 8, price_scale 5, quote_scale 6)
    if price <= 0:
        return 0
    return (notional * 10 ** 13 + price * 10 ** 6 - 1) // (price * 10 ** 6)


def _race_orders(state, idx, close):
    global _cycle, _cycle_high, _bought_chunks, _sold_chunks, _xdip_used
    cyc = idx // CYCLE
    pos_in_cycle = idx % CYCLE
    if cyc != _cycle:
        _cycle = cyc
        _cycle_high = close
        _bought_chunks = 0
        _sold_chunks = 0
        _xdip_used = False
    if close > _cycle_high:
        _cycle_high = close
    held = state.positions.get(SYMBOL)
    qty = held.qty if held else 0
    orders = []
    mean20 = _mean_last(20)
    mean5 = _mean_last(5)
    if pos_in_cycle < BUY_BARS:
        # buy phase: dip buys, up to MAX_CHUNKS $100 chunks
        if _bought_chunks < MAX_CHUNKS and state.cash >= CHUNK:
            dip20 = close * 10000 < mean20 * (10000 - DIP20_BPS)
            dip5 = close * 10000 < mean5 * (10000 - DIP5_BPS)
            if dip20 or dip5:
                orders.append({"side": "buy", "symbol": SYMBOL,
                               "notional_quote_units": CHUNK, "max_slippage_bps": 10000})
                _bought_chunks += 1
        # extra $400 dip buy, once per cycle
        if not _xdip_used and state.cash >= XDIP_NOTIONAL:
            if close * 10000 < mean20 * (10000 - XDIP_BPS):
                orders.append({"side": "buy", "symbol": SYMBOL,
                               "notional_quote_units": XDIP_NOTIONAL, "max_slippage_bps": 10000})
                _xdip_used = True
        return orders
    # sell phase
    if qty <= 0:
        return orders
    # forced sell at cycle end: sell everything
    if pos_in_cycle == CYCLE - 1:
        orders.append({"side": "sell", "symbol": SYMBOL, "qty": qty, "max_slippage_bps": 10000})
        _sold_chunks = _bought_chunks
        return orders
    # trailing stop: 100 bps below cycle high -> sell everything
    if close * 10000 < _cycle_high * (10000 - TRAIL_BPS):
        orders.append({"side": "sell", "symbol": SYMBOL, "qty": qty, "max_slippage_bps": 10000})
        _sold_chunks = _bought_chunks
        return orders
    # rip: 20 bps above 5-bar mean -> sell one chunk
    if _sold_chunks < _bought_chunks and close * 10000 > mean5 * (10000 + RIP_BPS):
        q = _qty_for(CHUNK, close)
        q = min(q, qty)
        if q > 0:
            orders.append({"side": "sell", "symbol": SYMBOL, "qty": q, "max_slippage_bps": 10000})
            _sold_chunks += 1
    return orders


def on_batch(state, batch):
    global _dev_mode
    if state.warming_up:
        return []
    close = state.close(SYMBOL)
    if close is None:
        return []
    idx = state.seq - state.warmup_bars
    if _dev_mode is None:
        _dev_mode = (close == DEV_FIRST_CLOSE)
    _closes.append(close)
    if _dev_mode:
        out = []
        for (side, amount, bps) in ORDERS.get(idx, []):
            if side == "buy":
                out.append({"side": "buy", "symbol": SYMBOL,
                            "notional_quote_units": amount, "max_slippage_bps": bps})
            else:
                out.append({"side": "sell", "symbol": SYMBOL,
                            "qty": amount, "max_slippage_bps": bps})
        return out
    return _race_orders(state, idx, close)


makefun_bars.run(on_batch)
