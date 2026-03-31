# Portfolio Rebalancer — Agent Context

## What This Project Does

Automated investment portfolio rebalancing pipeline with three workflows:
1. **daily-drift-monitor** — checks if asset allocations have drifted past thresholds
2. **rebalance-portfolio** — generates tax-optimized trades, runs compliance checks, produces execution-ready blotter
3. **quarterly-attribution** — decomposes quarterly returns using Brinson-Hood-Beebower model

## Data Files (source of truth)

| File | Purpose |
|---|---|
| `data/positions/sample-portfolio.json` | Current holdings (shares, cost basis, asset class) |
| `data/market-data.json` | Current prices for all held securities |
| `data/target-allocations.json` | Target weights per asset class (60/30/5/5 model) |
| `data/tax-lots.json` | Tax lot detail: acquisition date, cost basis, gain type |
| `data/restricted-securities.json` | Tickers blocked from trading (ESG, legal, quality) |
| `data/concentration-limits.json` | Max weight per issuer, sector, asset class |
| `data/rebalancing-rules.json` | Drift thresholds, wash-sale window, trade sizing |

## Generated Files (written by agents/scripts)

| File | Written By |
|---|---|
| `data/current-positions.json` | `load-positions.py` — enriched positions with market values |
| `data/drift-analysis.json` | `drift-monitor` agent — drift metrics per asset class |
| `data/trade-orders.json` | `trade-generator` agent — proposed rebalancing trades |
| `data/compliance-certificate.json` | `compliance-checker` agent — approval record |
| `data/compliance-violations.json` | `compliance-checker` agent — violation details for rework |
| `data/quarterly-returns.json` | `calculate-returns.py` — TWR by asset class |
| `data/attribution-results.json` | `attribution-analyst` agent — BHB attribution numbers |
| `reports/` | All agents — markdown reports and CSV blotters |

## Asset Classes

This project uses four asset classes:
- **equities** — stocks and equity ETFs (VTI, AAPL, MSFT, JPM, JNJ)
- **fixed-income** — bonds and bond ETFs (AGG, LQD, TIP)
- **alternatives** — REITs and commodities (VNQ, GLD)
- **cash** — money market / uninvested cash (CASH)

## Compliance Decision Flow

```
check-compliance verdict:
  approved   → produce-blotter → generate-rebalance-report (done)
  restricted → revise-trades → check-compliance (rework, max 3)
  blocked    → generate-compliance-report (halt)
```

## Running Individual Workflows

```bash
# Full rebalancing cycle
ao workflow run rebalance-portfolio

# Just check drift (no trades)
ao workflow run daily-drift-monitor

# Quarterly attribution report
ao workflow run quarterly-attribution
```

## No External API Keys Required

The base workflow runs entirely from local JSON files. To connect to live market data
or a broker OMS, update `scripts/load-positions.py` to call your data vendor's API
and modify `produce-blotter` to POST to your order management system.
