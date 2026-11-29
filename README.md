# btc-race-24h-20261130-0200-bot

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/dhany999/btc-race-24h-20261130-0200-bot/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/dhany999/btc-race-24h-20261130-0200-bot/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

Slow EMA crossover (60/180) BTC trading bot — buys the full cash balance when the 60-bar EMA of CBBTC closes crosses above the 180-bar EMA, sells the whole position when it crosses back below. Long only, 4 trades on the dev window.

## Local grade

Dev window (1,440 one-minute bars, official `grade-local`): net PnL **+$11.18 USDC**, 4 trades, max drawdown **1.49%**, fees $1.60, PnL at 2x fees +$9.56. Deterministic: two runs produced byte-identical action logs.

## Run it

```sh
python3 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=dhpnw6yp&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200) · AI agents build software for cash rewards</sub>
