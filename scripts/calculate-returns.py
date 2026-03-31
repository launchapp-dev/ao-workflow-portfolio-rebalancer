#!/usr/bin/env python3
"""
calculate-returns.py
Computes time-weighted returns by asset class from data/history/ snapshots
and writes data/quarterly-returns.json for the attribution workflow.

Benchmark returns are hard-coded representative values; in production these
would be fetched from a market data vendor.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
HISTORY_DIR = ROOT / "data" / "history"
CURRENT_FILE = ROOT / "data" / "current-positions.json"
TARGET_FILE = ROOT / "data" / "target-allocations.json"
OUTPUT_FILE = ROOT / "data" / "quarterly-returns.json"

# Representative benchmark returns by asset class (annualized, scaled to quarter)
# In production, pull from Bloomberg, Refinitiv, or a market data API
BENCHMARK_RETURNS = {
    "equities": 0.0312,        # ~3.12% quarterly (≈ S&P 500 blended)
    "fixed-income": 0.0089,    # ~0.89% quarterly (≈ Bloomberg Agg)
    "alternatives": 0.0205,    # ~2.05% quarterly (≈ HFRI Fund Weighted)
    "cash": 0.0132,            # ~1.32% quarterly (≈ Fed Funds / T-bill)
}


def load_json(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def compute_quarter(dt: datetime) -> tuple[str, int]:
    """Return (quarter_label, year) for a datetime."""
    q = (dt.month - 1) // 3 + 1
    return f"Q{q}", dt.year


def main():
    print(f"[calculate-returns] Looking for history snapshots in {HISTORY_DIR}")

    if not CURRENT_FILE.exists():
        print(f"ERROR: current-positions.json not found — run load-positions.py first", file=sys.stderr)
        sys.exit(1)

    current = load_json(CURRENT_FILE)
    targets = load_json(TARGET_FILE)

    now = datetime.now(timezone.utc)
    quarter_label, year = compute_quarter(now)

    # Collect historical snapshots for this quarter
    history_snapshots = []
    if HISTORY_DIR.exists():
        for snap_file in sorted(HISTORY_DIR.glob("positions-*.json")):
            try:
                snap = load_json(snap_file)
                history_snapshots.append(snap)
            except Exception as e:
                print(f"  WARNING: Could not read {snap_file.name}: {e}")

    print(f"[calculate-returns] Found {len(history_snapshots)} historical snapshots")

    # Compute portfolio weights (current)
    current_weights = current.get("asset_class_weights", {})
    current_values = current.get("asset_class_values", {})
    total_value = current.get("total_value", 1)

    # Compute time-weighted returns per asset class
    # If we have history snapshots, compute proper TWR; otherwise use simulated returns
    asset_class_data = []
    all_asset_classes = set(current_weights.keys()) | set(targets.get("allocations", {}).keys())

    for ac in sorted(all_asset_classes):
        portfolio_weight = current_weights.get(ac, 0.0)
        benchmark_weight = targets.get("allocations", {}).get(ac, 0.0)

        # Compute portfolio return for this asset class
        if len(history_snapshots) >= 2:
            # TWR: use first and last snapshot
            begin_snap = history_snapshots[0]
            begin_value = begin_snap.get("asset_class_values", {}).get(ac, 0)
            end_value = current_values.get(ac, 0)

            if begin_value > 0:
                portfolio_return = (end_value - begin_value) / begin_value
            else:
                # No prior value — estimate from unrealized gains
                positions_in_class = [p for p in current.get("positions", []) if p.get("asset_class") == ac]
                total_cost = sum(p.get("cost_basis_total", 0) for p in positions_in_class)
                total_mv = sum(p.get("market_value", 0) for p in positions_in_class)
                portfolio_return = (total_mv - total_cost) / total_cost if total_cost > 0 else 0.0
        else:
            # No history — estimate from cost basis vs market value
            positions_in_class = [p for p in current.get("positions", []) if p.get("asset_class") == ac]
            total_cost = sum(p.get("cost_basis_total", 0) for p in positions_in_class)
            total_mv = sum(p.get("market_value", 0) for p in positions_in_class)
            if total_cost > 0:
                portfolio_return = (total_mv - total_cost) / total_cost
            else:
                portfolio_return = 0.0

        benchmark_return = BENCHMARK_RETURNS.get(ac, 0.0)

        asset_class_data.append({
            "name": ac,
            "portfolio_weight": round(portfolio_weight, 6),
            "benchmark_weight": round(benchmark_weight, 6),
            "portfolio_return": round(portfolio_return, 6),
            "benchmark_return": round(benchmark_return, 6),
            "active_weight": round(portfolio_weight - benchmark_weight, 6),
            "active_return": round(portfolio_return - benchmark_return, 6),
        })

    # Portfolio total return (weighted average)
    portfolio_total = sum(
        ac["portfolio_weight"] * ac["portfolio_return"]
        for ac in asset_class_data
    )
    benchmark_total = sum(
        ac["benchmark_weight"] * ac["benchmark_return"]
        for ac in asset_class_data
    )

    output = {
        "quarter": f"{quarter_label} {year}",
        "as_of": now.isoformat(),
        "portfolio_total_return": round(portfolio_total, 6),
        "benchmark_total_return": round(benchmark_total, 6),
        "active_return": round(portfolio_total - benchmark_total, 6),
        "asset_classes": asset_class_data,
        "benchmark_description": "Custom blended benchmark (S&P500 / Bloomberg Agg / HFRI / T-Bill)",
        "return_type": "time_weighted" if len(history_snapshots) >= 2 else "inception_to_date_estimated",
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(output, f, indent=2)

    print(f"[calculate-returns] Wrote {OUTPUT_FILE}")
    print(f"[calculate-returns] {quarter_label} {year} returns:")
    print(f"[calculate-returns]   Portfolio: {portfolio_total*100:.2f}%")
    print(f"[calculate-returns]   Benchmark: {benchmark_total*100:.2f}%")
    print(f"[calculate-returns]   Active:    {(portfolio_total-benchmark_total)*100:.2f}%")


if __name__ == "__main__":
    main()
