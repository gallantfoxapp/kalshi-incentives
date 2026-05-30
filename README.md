# kalshi-incentives

Small, dependency-free Python tooling for the **structural** side of trading on
[Kalshi](https://kalshi.com): what you pay in fees, and which markets pay you
back through Kalshi's Volume and Liquidity Incentive Programs.

It does three things:

1. **Fee math** — Kalshi's published per-trade fee formula, with per-series overrides.
2. **Incentive programs** — a typed client for Kalshi's public, unauthenticated
   `/incentive_programs` endpoint.
3. **Fill analysis** — point it at a CSV export of your fills and it reports total
   fees, a maker/taker split, a per-series breakdown, and (optionally) which of
   your traded series currently run an incentive program.

No API key required. No third-party dependencies — just the Python standard library.

## Why

If you trade on Kalshi with any volume, two numbers quietly compound: the fees
you pay, and the rebates you *could* be earning by providing liquidity where
Kalshi is paying for it. Both are governed by published, knowable rules — but
they're tedious to compute by hand. This is the small tool I wanted while
auditing my own activity.

## Install

```bash
pip install -e .
# or, for development:
pip install -e ".[dev]"
```

Requires Python 3.10+.

## Usage

### Fee for a single trade

```bash
$ kalshi-incentives fee --count 100 --price 0.50
100 contracts @ $0.50
  taker fee: $1.75
  maker fee: $0.00  (0 on most standard markets)
```

### List live incentive programs

```bash
$ kalshi-incentives incentives --type liquidity
```

Filter by `--status {all,active,upcoming,closed,paid_out}` and
`--type {all,liquidity,volume}`.

### Analyze your fills

Export your fills to a CSV (headers are matched flexibly — see below) and run:

```bash
$ kalshi-incentives analyze fills.csv --check-incentives
```

`--check-incentives` fetches the currently active programs and flags which of
your traded series are covered.

### As a library

```python
from kalshi_incentives import trade_fee, fetch_incentives, load_fills, summarize

trade_fee(100, 0.50)                      # 1.75
summarize(load_fills("fills.csv")).total_fees
[p.market_ticker for p in fetch_incentives(type="liquidity")]
```

## The fee formula

Kalshi charges a fee on the **taker** side of every trade, and on the **maker**
side for some series and special events (most standard markets have a 0% maker
fee). The general schedule:

```
fee = roundup_to_cent( rate × contracts × price × (1 − price) )
```

with `rate = 0.07` for takers by default and `price` the contract's dollar price.
The fee curve peaks at `price = 0.50` (max $0.0175/contract for takers) and is
symmetric around it. Fees round **up** to the next cent.

Per-series rates and special-event maker fees vary; pass a `FeeSchedule` with
overrides to match the exact market you're trading. Kalshi also runs an
order-level rounding accumulator that issues whole-cent rebates once cumulative
rounding exceeds a cent — this library computes the per-fill charge and does not
model that accumulator, so totals are a slight (conservative) over-estimate.

Sources: [fee schedule](https://kalshi.com/fee-schedule) ·
[fee rounding](https://docs.kalshi.com/getting_started/fee_rounding).

## CSV format

`analyze` reads a CSV with these columns (header names matched case-insensitively):

| Field      | Aliases accepted                                       | Notes                          |
|------------|--------------------------------------------------------|--------------------------------|
| `ticker`   | `market_ticker`, `market`                              | full market ticker             |
| `count`    | `count_fp`, `contracts`, `quantity`, `qty`             | may be fractional              |
| `price`    | `yes_price_dollars`, `price_dollars`, `fill_price`     | dollars, 0–1                   |
| `is_taker` | `taker`, `role`, `maker_or_taker` *(optional)*         | `taker`/`maker`; defaults taker |

See [`examples/fills.sample.csv`](examples/fills.sample.csv). Your real fill
exports are git-ignored by default.

## Tests

```bash
pytest
```

## Disclaimer

Not affiliated with or endorsed by Kalshi. Fee and incentive rules change; this
encodes the published schedule as of early 2026 and is provided for
informational purposes only — not financial advice. Verify against Kalshi's
current [fee schedule](https://kalshi.com/fee-schedule) and
[incentive program](https://kalshi.com/incentives) terms before relying on any
figure.

## License

MIT — see [LICENSE](LICENSE).
