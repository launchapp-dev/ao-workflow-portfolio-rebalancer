#!/usr/bin/env python3
"""
load-positions.py
Reads position files from data/positions/, enriches with market prices from
data/market-data.json, and writes consolidated data/current-positions.json.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
POSITIONS_DIR = ROOT / "data" / "positions"
MARKET_DATA_FILE = ROOT / "data" / "market-data.json"
OUTPUT_FILE = ROOT / "data" / "current-positions.json"


def load_json(path: Path) -> dict | list:
    with open(path) as f:
        return json.load(f)


def main():
    print(f"[load-positions] Loading positions from {POSITIONS_DIR}")

    if not POSITIONS_DIR.exists():
        print(f"ERROR: positions directory not found at {POSITIONS_DIR}", file=sys.stderr)
        sys.exit(1)

    # Load market data
    if not MARKET_DATA_FILE.exists():
        print(f"ERROR: market data not found at {MARKET_DATA_FILE}", file=sys.stderr)
        sys.exit(1)

    market_data = load_json(MARKET_DATA_FILE)
    prices = {item["ticker"]: item["price"] for item in market_data["securities"]}
    print(f"[load-positions] Loaded prices for {len(prices)} securities")

    # Load all position files
    all_positions = []
    for pos_file in sorted(POSITIONS_DIR.glob("*.json")):
        print(f"[load-positions] Reading {pos_file.name}")
        portfolio = load_json(pos_file)
        account_id = portfolio.get("account_id", pos_file.stem)

        for holding in portfolio.get("holdings", []):
            ticker = holding["ticker"]
            shares = holding["shares"]
            price = prices.get(ticker)

            if price is None:
                print(f"  WARNING: No price for {ticker}, using cost_basis as price estimate")
                price = holding.get("cost_basis_per_share", 0)

            market_value = shares * price
            all_positions.append({
                "account_id": account_id,
                "ticker": ticker,
                "asset_class": holding.get("asset_class", "unknown"),
                "sector": holding.get("sector", "unknown"),
                "shares": shares,
                "current_price": price,
                "market_value": round(market_value, 2),
                "cost_basis_per_share": holding.get("cost_basis_per_share", 0),
                "cost_basis_total": round(shares * holding.get("cost_basis_per_share", 0), 2),
                "unrealized_gain_loss": round(market_value - shares * holding.get("cost_basis_per_share", 0), 2),
            })

    if not all_positions:
        print("ERROR: No positions loaded", file=sys.stderr)
        sys.exit(1)

    # Compute totals
    total_value = sum(p["market_value"] for p in all_positions)

    # Compute asset class breakdowns
    asset_class_totals: dict[str, float] = {}
    for p in all_positions:
        ac = p["asset_class"]
        asset_class_totals[ac] = asset_class_totals.get(ac, 0) + p["market_value"]

    asset_class_weights = {
        ac: round(val / total_value, 6)
        for ac, val in asset_class_totals.items()
    }

    output = {
        "as_of": datetime.now(timezone.utc).isoformat(),
        "total_value": round(total_value, 2),
        "asset_class_values": {k: round(v, 2) for k, v in asset_class_totals.items()},
        "asset_class_weights": asset_class_weights,
        "positions": all_positions,
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(output, f, indent=2)

    print(f"[load-positions] Wrote {len(all_positions)} positions to {OUTPUT_FILE}")
    print(f"[load-positions] Total portfolio value: ${total_value:,.2f}")
    for ac, weight in asset_class_weights.items():
        print(f"[load-positions]   {ac}: {weight*100:.2f}% (${asset_class_totals[ac]:,.2f})")


if __name__ == "__main__":
    main()
