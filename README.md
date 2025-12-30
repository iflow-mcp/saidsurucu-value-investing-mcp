# Value Investing MCP

Warren Buffett value investing MCP server for US stock markets.

## Status

✅ All tests passing (23/23) - Production ready

## Features

### 12 MCP Tools

**Core Calculations (0-7):**

0. **🔍 Ticker Search**: Find stock ticker symbols by company name (SEC EDGAR)
1. **💰 Owner Earnings**: Calculate true economic earnings (NI + D&A - CapEx - ΔWC)
2. **📊 Intrinsic Value**: 10-year DCF with Buffett parameters
3. **🛡️ Moat Score**: Economic moat assessment (10 factors, 0-100)
4. **⚖️ Margin of Safety**: Risk-adjusted buy signals with moat thresholds
5. **🎯 Position Sizing**: Modified Kelly Criterion (max 15% position)
6. **📈 Buffett Indicator**: Market valuation (Total Market Cap / GDP)
7. **✨ Complete Analysis**: All-in-one comprehensive stock analysis

**Raw Data Access (8-11):**

8. **📄 Financial Statements**: Balance Sheet, Income Statement, Cash Flow (quarterly/annual)
9. **🏢 Company Info**: Profile, sector, industry, market cap, employees
10. **📉 Historical Prices**: OHLCV price data with flexible periods
11. **📊 Analyst Estimates**: Growth estimates, price targets, EPS forecasts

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

### Use as MCP Tools

**Core Calculations:**
```python
# Search for ticker
await search_ticker("Apple")
# Returns: {"ticker": "AAPL", "name": "Apple Inc."}

# Calculate Owner Earnings
await calculate_owner_earnings("AAPL")

# Calculate Intrinsic Value
await calculate_intrinsic_value("AAPL")

# Complete analysis
await analyze_stock_complete("AAPL", portfolio_size=100000)
```

**Raw Data Access:**
```python
# Get financial statements
await get_financial_statements("AAPL", "income_statement", "quarterly")
await get_financial_statements("AAPL", "balance_sheet", "annual")
await get_financial_statements("AAPL", "cash_flow", "quarterly")

# Get company info
await get_company_info("AAPL")
# Returns: CompanyInfoSonucu with sector, industry, market cap, employees, etc.

# Get historical prices
await get_historical_prices("AAPL", period="1y", interval="1d")
await get_historical_prices("AAPL", period="5y", interval="1wk")

# Get analyst estimates
await get_analyst_estimates("AAPL")
# Returns: Price targets, growth estimates, EPS forecasts
```

### Popular Tickers

**Technology**: AAPL (Apple), MSFT (Microsoft), GOOGL (Alphabet), META (Meta), NVDA (Nvidia)
**Finance**: BRK-B (Berkshire Hathaway), JPM (JPMorgan), BAC (Bank of America)
**Consumer**: KO (Coca-Cola), WMT (Walmart), PG (Procter & Gamble), JNJ (Johnson & Johnson)
**Auto**: TSLA (Tesla), F (Ford), GM (General Motors)

## Data Sources

- **SEC EDGAR**: Company ticker lookup
- **Yahoo Finance**: Stock financials, prices, analyst estimates
- **World Bank API**: GDP data for terminal growth rates

## Markets Supported

- US markets only (NASDAQ, NYSE, S&P 500)
