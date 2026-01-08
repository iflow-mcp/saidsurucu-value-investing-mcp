# Value Investing MCP

Warren Buffett value investing MCP server for US stock markets.

## Features

### 17 MCP Tools

**Core Calculations (0-7):**

0. **Ticker Search**: Find stock ticker symbols by company name (SEC EDGAR)
1. **Owner Earnings**: Calculate true economic earnings (NI + D&A - CapEx - ΔWC)
2. **Intrinsic Value**: 10-year DCF with Buffett parameters
3. **Moat Score**: Economic moat assessment (10 factors, 0-100)
4. **Margin of Safety**: Risk-adjusted buy signals with moat thresholds
5. **Position Sizing**: Modified Kelly Criterion (max 15% position)
6. **Buffett Indicator**: Market valuation (Total Market Cap / GDP)
7. **Complete Analysis**: All-in-one comprehensive stock analysis

**Raw Data Access (8-11):**

8. **Financial Statements**: Balance Sheet, Income Statement, Cash Flow (quarterly/annual)
9. **Company Info**: Profile, sector, industry, market cap, employees
10. **Historical Prices**: OHLCV price data with flexible periods
11. **Analyst Estimates**: Growth estimates, price targets, EPS forecasts

**Consolidated Analysis (12-16):**

12. **Stock Screener**: Filter stocks with 96 equity filters (yfscreen)
13. **Ownership Analysis**: Insider & institutional ownership patterns
14. **Dividend Analysis**: 5-factor dividend safety scoring
15. **Analyst Ratings**: Consensus, price targets, earnings estimates
16. **Risk Metrics**: Multi-dimensional risk assessment (Altman Z-Score)

## Installation

```bash
cd value-investing-mcp
uv sync
```

## Usage

### Start the MCP Server

```bash
uv run python value_investing_server.py
```

### Example Tool Calls

```python
# Search for ticker
await search_ticker("Apple")

# Calculate Owner Earnings
await calculate_owner_earnings("AAPL")

# Calculate Intrinsic Value
await calculate_intrinsic_value("AAPL")

# Complete analysis
await analyze_stock_complete("AAPL", portfolio_size=100000)

# Get financial statements
await get_financial_statements("AAPL", "income_statement", "quarterly")

# Screen stocks
await screen_stocks(market_cap_min=10000000000, pe_max=20)

# Risk assessment
await analyze_risk_metrics("AAPL")
```

## Data Sources

- **SEC EDGAR**: Company ticker lookup
- **Yahoo Finance**: Stock financials, prices, analyst estimates
- **World Bank API**: GDP data for terminal growth rates
- **yfscreen**: Stock screening filters

## Markets Supported

US markets only (NASDAQ, NYSE, S&P 500)
