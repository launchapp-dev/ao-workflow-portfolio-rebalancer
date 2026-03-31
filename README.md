# Portfolio Rebalancer

Automated investment portfolio rebalancing pipeline — calculate drift from target allocations, generate tax-optimized trade orders, validate against compliance constraints, and produce performance attribution reports.

## Workflow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│  DAILY DRIFT MONITOR (cron: 6:00 AM)                               │
│                                                                     │
│  load-positions ──► calculate-drift ──► check-drift-status         │
│     (python)            (haiku)              (haiku)               │
│                                          ┌────┴──────────────┐     │
│                                    within-band  approaching  │     │
│                                    rebalance-required        │     │
│                                          └──► generate-drift-report │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│  REBALANCE PORTFOLIO (default, cron: 1st of month 7:00 AM)         │
│                                                                     │
│  load-positions ──► calculate-drift ──► generate-trades            │
│     (python)            (haiku)            (sonnet)                │
│                                               │                    │
│                                    ┌──────────▼──────────┐         │
│                                    │   check-compliance  │         │
│                                    │      (haiku)        │         │
│                                    └──┬───────┬──────────┘         │
│                                 approved restricted  blocked       │
│                                    │      │              │          │
│                                    │   revise-trades  generate-    │
│                                    │   (sonnet)◄──────  compliance │
│                                    │   rework loop     report      │
│                                    │   max 3 attempts  (haiku)     │
│                                    ▼                               │
│                             produce-blotter ──► generate-rebalance │
│                                (sonnet)            -report (haiku) │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│  QUARTERLY ATTRIBUTION (cron: Jan/Apr/Jul/Oct 1st 8:00 AM)         │
│                                                                     │
│  load-positions ──► calculate-returns ──► generate-attribution     │
│     (python)            (python)              (opus)               │
│                                              [BHB model]           │
└─────────────────────────────────────────────────────────────────────┘
```

## Quick Start

```bash
cd examples/portfolio-rebalancer
ao daemon start

# Run the full rebalancing workflow immediately
ao workflow run rebalance-portfolio

# Run just the drift check
ao workflow run daily-drift-monitor

# Run quarterly attribution
ao workflow run quarterly-attribution

# Watch live logs
ao daemon stream --pretty
```

## Agents

| Agent | Model | Role |
|---|---|---|
| **drift-monitor** | claude-haiku-4-5 | Loads positions, calculates allocation drift vs targets, decides if rebalancing is needed |
| **trade-generator** | claude-sonnet-4-6 | Generates tax-optimized rebalancing trades (prefer losses > LTCG > STCG, avoid wash sales) |
| **compliance-checker** | claude-haiku-4-5 | Validates trades against restricted securities, concentration limits, regulatory rules |
| **trade-executor** | claude-sonnet-4-6 | Produces CSV blotter, FIX-format orders, and execution summary ready for broker submission |
| **attribution-analyst** | claude-opus-4-6 | Generates institutional-quality quarterly attribution reports using Brinson-Hood-Beebower model |

## AO Features Demonstrated

| Feature | Where |
|---|---|
| **Scheduled workflows** | 3 cron schedules: daily (6 AM), monthly (1st), quarterly (Jan/Apr/Jul/Oct) |
| **Decision routing** | `check-drift-status`: within-band / approaching-threshold / rebalance-required |
| **Rework loop** | `check-compliance` → `revise-trades` → `check-compliance` (max 3 attempts) |
| **Hard block routing** | `blocked` verdict routes to compliance report and halts execution |
| **Command phases** | Python scripts for position loading and return calculation |
| **Multi-model pipeline** | haiku for fast checks, sonnet for trade generation, opus for attribution narrative |
| **Output contracts** | Structured JSON outputs (drift-analysis, trade-orders, compliance-certificate) |
| **Post-success merge** | Auto-merge rebalancing run outputs to main branch |

## Data Layout

```
data/
├── positions/
│   └── sample-portfolio.json    # Holdings: ticker, shares, cost basis, asset class
├── target-allocations.json      # Target weights: 60% equities / 30% bonds / 5% alts / 5% cash
├── market-data.json             # Current prices for all held securities
├── tax-lots.json                # Tax lot records: acquisition date, cost basis, gain type
├── restricted-securities.json   # Tickers blocked from trading (ESG, legal, quality)
├── concentration-limits.json    # Max 5% per issuer, 25% per sector
├── rebalancing-rules.json       # Drift threshold 2%, wash-sale window 30 days, min $1k trade
└── [generated by workflow]
    ├── current-positions.json   # Enriched positions with market values
    ├── drift-analysis.json      # Drift metrics per asset class
    ├── trade-orders.json        # Proposed trades with tax-lot selection
    ├── compliance-certificate.json
    └── quarterly-returns.json   # Time-weighted returns by asset class

reports/                         # Generated markdown reports and CSV blotters
scripts/
├── load-positions.py            # Enriches positions with live prices
└── calculate-returns.py         # Computes TWR for attribution
templates/
└── trade-blotter.csv            # Column template for execution blotters
```

## Requirements

| Requirement | Details |
|---|---|
| **Python 3.8+** | Required for `load-positions.py` and `calculate-returns.py` |
| **Node.js** | Required for MCP servers (via npx) |
| **No API keys** | Base workflow uses local JSON files only |
| **Optional** | Connect to portfolio management system / market data vendor for live data |

### MCP Servers Used

- `@modelcontextprotocol/server-filesystem` — agents read/write data and report files
- `@modelcontextprotocol/server-sequential-thinking` — structured multi-step reasoning for trade optimization and attribution

## Sample Portfolio

The sample portfolio is a $600K+ balanced account with 11 holdings across 4 asset classes.
Current allocation is slightly overweight equities and underweight fixed income, which will
trigger the rebalancing workflow to generate sell orders for VTI/MSFT and buy orders for AGG/LQD.

Run `ao workflow run rebalance-portfolio` to see the full pipeline in action.
