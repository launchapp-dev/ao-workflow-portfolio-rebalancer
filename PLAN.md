# Portfolio Rebalancer — Build Plan

## Overview

A portfolio rebalancing pipeline that monitors drift from target allocations, generates tax-optimized trade orders, validates against compliance constraints, and produces performance attribution reports. Three workflows cover the full lifecycle: daily drift monitoring, monthly rebalancing, and quarterly performance attribution.

## Agents

| Agent | Model | Role |
|---|---|---|
| **drift-monitor** | claude-haiku-4-5 | Ingests positions, calculates drift from target weights per asset class |
| **trade-generator** | claude-sonnet-4-6 | Generates rebalancing trade orders with tax-lot optimization (minimize short-term gains) |
| **compliance-checker** | claude-haiku-4-5 | Validates trades against concentration limits, restricted securities, and regulatory constraints |
| **trade-executor** | claude-sonnet-4-6 | Produces execution-ready trade blotters and order files |
| **attribution-analyst** | claude-opus-4-6 | Generates quarterly performance attribution reports with factor decomposition |

All agents use `filesystem` + `sequential-thinking` MCP servers.

## Phase Pipeline

### Workflow 1: daily-drift-monitor (scheduled daily at 6:00 AM)

```
load-positions (command: python3 scripts/load-positions.py)
  → calculate-drift (agent: drift-monitor)
  → check-drift-status (decision: drift-monitor)
      verdict: within-band → generate-drift-report
      verdict: approaching-threshold → generate-drift-report
      verdict: rebalance-required → [triggers manual rebalance-portfolio workflow run]
  → generate-drift-report (agent: drift-monitor)
```

**Purpose:** Daily health check. Loads current portfolio positions, computes drift from target allocation model, and decides if rebalancing is needed.

### Workflow 2: rebalance-portfolio (default workflow, triggered on threshold breach or monthly schedule)

```
load-positions (command: python3 scripts/load-positions.py)
  → calculate-drift (agent: drift-monitor)
  → generate-trades (agent: trade-generator)
  → check-compliance (decision: compliance-checker)
      verdict: approved → produce-blotter
      verdict: restricted → revise-trades (rework → generate-trades, max 3)
      verdict: blocked → generate-compliance-report
  → produce-blotter (agent: trade-executor)
  → generate-rebalance-report (agent: drift-monitor)
```

**Purpose:** Full rebalancing cycle. Calculates drift, generates tax-optimized trades, runs compliance checks with rework loop, produces execution-ready blotters.

### Workflow 3: quarterly-attribution (scheduled quarterly on 1st of Jan/Apr/Jul/Oct)

```
load-positions (command: python3 scripts/load-positions.py)
  → calculate-returns (command: python3 scripts/calculate-returns.py)
  → generate-attribution (agent: attribution-analyst)
```

**Purpose:** Quarterly performance attribution — decomposes returns into allocation effect, selection effect, and interaction effect by asset class.

## Decision Contracts

### check-drift-status
- **within-band**: All asset classes within drift tolerance (e.g., ±2%) → no action needed
- **approaching-threshold**: Some asset classes within 50% of threshold → advisory report
- **rebalance-required**: One or more asset classes exceed drift threshold → trigger rebalance

### check-compliance
- **approved**: All trades pass concentration limits, no restricted securities → proceed to execution
- **restricted**: Some trades involve restricted securities or near-concentration limits → rework trades
- **blocked**: Trades violate hard regulatory constraints → stop and report

## Data Layout

```
data/
├── positions/              # Current portfolio positions (CSV/JSON per account)
│   └── sample-portfolio.json
├── target-allocations.json # Target weights per asset class
├── tax-lots.json           # Tax lot records for each holding (cost basis, acquisition date)
├── restricted-securities.json  # Securities that cannot be traded
├── concentration-limits.json   # Max weight per issuer, sector, asset class
├── rebalancing-rules.json  # Threshold-based, calendar-based, or hybrid rules
├── market-data.json        # Current prices (populated by load-positions.py)
├── history/                # Archived reports and blotters
└── *.json                  # Generated outputs (drift-analysis, trade-orders, blotter, etc.)

reports/                    # Generated markdown reports
scripts/                    # Python scripts for position loading and return calculation
templates/                  # Trade blotter CSV template
```

## Supporting Files to Create

### Scripts
- `scripts/load-positions.py` — Reads position files from data/positions/, enriches with market-data.json prices, writes data/current-positions.json
- `scripts/calculate-returns.py` — Computes time-weighted returns by asset class from data/history/, writes data/quarterly-returns.json

### Config / Sample Data
- `data/positions/sample-portfolio.json` — Sample multi-asset portfolio (equities, fixed income, alternatives, cash)
- `data/target-allocations.json` — Target allocation model (e.g., 60/30/5/5)
- `data/tax-lots.json` — Sample tax lot records with cost basis and dates
- `data/restricted-securities.json` — List of restricted tickers with reason codes
- `data/concentration-limits.json` — Max issuer 5%, max sector 25%, max asset class deviation ±5%
- `data/rebalancing-rules.json` — Drift thresholds, minimum trade size, wash sale window
- `data/market-data.json` — Sample market prices for all held securities

### Templates
- `templates/trade-blotter.csv` — Column template: order_id, account, side, ticker, quantity, price, notional, tax_lot_id, estimated_gain_loss, gain_type

### Other
- `.env.example` — GITHUB_TOKEN for compliance issue creation
- `CLAUDE.md` — Project documentation
- `README.md` — User-facing documentation

## MCP Servers

```yaml
mcp_servers:
  filesystem:
    command: npx
    args: ["-y", "@modelcontextprotocol/server-filesystem", "."]
  sequential-thinking:
    command: npx
    args: ["-y", "@modelcontextprotocol/server-sequential-thinking"]
  github:
    command: npx
    args: ["-y", "gh-cli-mcp"]
```

## Schedules

```yaml
schedules:
  - id: daily-drift
    cron: "0 6 * * *"
    workflow_ref: daily-drift-monitor
    enabled: true
  - id: monthly-rebalance
    cron: "0 7 1 * *"
    workflow_ref: rebalance-portfolio
    enabled: true
  - id: quarterly-attribution
    cron: "0 8 1 1,4,7,10 *"
    workflow_ref: quarterly-attribution
    enabled: true
```

## Features Demonstrated

- **Scheduled workflows**: daily drift monitoring, monthly rebalancing, quarterly attribution
- **Multi-agent pipeline**: 5 specialized agents across the investment lifecycle
- **Command phases**: Python scripts for position loading and return calculation
- **Decision contracts**: drift-status (within-band/approaching-threshold/rebalance-required), compliance (approved/restricted/blocked)
- **Phase routing**: rework loop on restricted trades back to trade generation
- **Output contracts**: trade blotters, drift reports, performance attribution, compliance certificates
- **Model variety**: haiku for fast checks, sonnet for trade generation, opus for attribution narrative
