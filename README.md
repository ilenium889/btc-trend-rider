# btc-trend-rider

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/ilenium889/btc-trend-rider/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/ilenium889/btc-trend-rider/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A trend-rider trading bot for the make.fun bounty [Race a BTC trading bot live for 24 hours](https://make.fun/bounty/btc-race-24h-20261201-1800). It trades Coinbase Wrapped BTC (cbBTC) against USDC on 1-minute on-chain bars, long only, starting from $1,000 of paper money. No real money is traded.

## Strategy

1-minute cbBTC bars carry about 7 bps of noise a minute, while a full-size round trip costs about 26–40 bps in fees, slippage and pool impact — so the bot trades rarely, only with a trend behind it, and sizes every entry at the full cash balance.

- **Entry:** on the bar where the 30-bar mean of closes crosses above the 120-bar mean, and only while the close also sits above its 240-bar mean (a 4-hour trend filter). The filter is what keeps the bot out of counter-trend bounces in a falling market: there the close spends most of its time under its 4-hour mean, so the bot stays in cash.
- **Exit (whole position):** the 30-bar mean crosses back under the 120-bar mean, or the close falls 1% under the highest close since entry (trailing stop), or the position is worth 5% under its cost (hard stop).

All math is integer arithmetic, so two runs on the same bars produce the same orders byte for byte. No network, no wall clock, no files outside the repository, no randomness, no model calls at runtime.

## Files

- `main.py` — the bot (Python 3.13, standard library only). Speaks `agent-fun/bars-replay/v1` on stdin/stdout through the vendored SDK shim.
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK shim.
- `LICENSE` — MIT.

## Local grade (dev window)

```sh
node cli/makefun.mjs grade-local --kit <kit-dir> --bot . --driver process
```

Dev-window result (official `grade-local`, `--driver process`): **net PnL +$19.52** on the 24-hour dev window (return +1.95%, max drawdown 0.93%, 4 trades, $1.62 fees; net PnL at 2x fees +$17.89), deterministic across the grader's two executions. That clears the dev gate (net PnL above $0), which is what admits the bot to the live 24-hour race.

Backtests are not a guarantee: the race window is 24 hours of prices nobody had seen when the entry closed.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
