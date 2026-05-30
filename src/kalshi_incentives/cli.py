"""Command-line interface for kalshi-incentives.

    kalshi-incentives fee --count 100 --price 0.50
    kalshi-incentives incentives --type liquidity
    kalshi-incentives analyze fills.csv --check-incentives
"""

from __future__ import annotations

import argparse
import sys

from .analyze import load_fills, match_active_incentives, summarize
from .fees import FeeSchedule, trade_fee
from .incentives import fetch_incentives


def _cmd_fee(args: argparse.Namespace) -> int:
    schedule = FeeSchedule()
    taker = trade_fee(args.count, args.price, is_taker=True, schedule=schedule)
    maker = trade_fee(args.count, args.price, is_taker=False, schedule=schedule)
    print(f"{args.count:g} contracts @ ${args.price:.2f}")
    print(f"  taker fee: ${taker:.2f}")
    print(f"  maker fee: ${maker:.2f}  (0 on most standard markets)")
    return 0


def _cmd_incentives(args: argparse.Namespace) -> int:
    programs = fetch_incentives(status=args.status, type=args.type)
    if not programs:
        print(f"No {args.status} {args.type} incentive programs found.")
        return 0
    print(f"{len(programs)} {args.status} incentive program(s):\n")
    for p in programs:
        reward = f"${p.period_reward:,}" if p.period_reward is not None else "—"
        print(f"  [{p.incentive_type:<9}] {p.market_ticker}")
        if p.description:
            print(f"      {p.description}")
        print(f"      {p.start_date} → {p.end_date}   period reward: {reward}")
    return 0


def _cmd_analyze(args: argparse.Namespace) -> int:
    fills = load_fills(args.csv)
    if not fills:
        print("No fills found in CSV.")
        return 0
    summary = summarize(fills)

    print(f"Fills analyzed: {summary.fill_count:,}")
    print(f"Contracts:      {summary.contracts:,.0f}")
    print(f"Total fees:     ${summary.total_fees:,.2f}")
    print(f"  taker:        ${summary.taker_fees:,.2f}")
    print(f"  maker:        ${summary.maker_fees:,.2f}")
    print(f"Effective rate: ${summary.effective_rate:.4f} / contract\n")

    print("By series (top fee payers):")
    for series, stat in list(summary.by_series.items())[:15]:
        print(
            f"  {series:<14} {stat.fills:>5} fills  "
            f"{stat.contracts:>9,.0f} contracts  ${stat.fees:>8,.2f}"
        )

    if args.check_incentives:
        print("\nChecking active incentive programs for your traded series…")
        programs = fetch_incentives(status="active", type="all")
        matches = match_active_incentives(fills, programs)
        if not matches:
            print("  No active incentive programs cover the series you traded.")
        else:
            for series, progs in matches.items():
                kinds = ", ".join(sorted({p.incentive_type for p in progs}))
                print(f"  {series}: {len(progs)} active program(s) [{kinds}]")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kalshi-incentives",
        description="Fee math and incentive-program tooling for Kalshi.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    fee = sub.add_parser("fee", help="Compute the fee for a single trade.")
    fee.add_argument("--count", type=float, required=True, help="Number of contracts.")
    fee.add_argument("--price", type=float, required=True, help="Price in dollars (0-1).")
    fee.set_defaults(func=_cmd_fee)

    inc = sub.add_parser("incentives", help="List Kalshi incentive programs.")
    inc.add_argument(
        "--status",
        choices=["all", "active", "upcoming", "closed", "paid_out"],
        default="active",
    )
    inc.add_argument("--type", choices=["all", "liquidity", "volume"], default="all")
    inc.set_defaults(func=_cmd_incentives)

    ana = sub.add_parser("analyze", help="Analyze a fills CSV for fees paid.")
    ana.add_argument("csv", help="Path to a CSV of fills.")
    ana.add_argument(
        "--check-incentives",
        action="store_true",
        help="Cross-reference traded series against active incentive programs.",
    )
    ana.set_defaults(func=_cmd_analyze)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
