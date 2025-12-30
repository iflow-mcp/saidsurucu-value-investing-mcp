# MCP Client Testing Guide

Comprehensive testing guide for the Value Investing MCP Server using FastMCP's Client API.

## Overview

This test suite validates all 12 tools in the value-investing-mcp server using an in-memory transport for fast, reliable testing. The tests are executed sequentially using the AAPL and MSFT tickers as primary test subjects.

## Installation

Before running tests, ensure dependencies are installed:

```bash
cd /Users/saidsurucu/Documents/GitHub/value-investing-mcp
uv sync
```

This will install all required dependencies including:
- `fastmcp>=0.5.0` - MCP client/server framework
- `yfinance>=0.2.50` - Yahoo Finance data provider
- `pandas>=2.0.0` - Data manipulation
- `httpx>=0.27.0` - Async HTTP client
- `pydantic>=2.0.0` - Data validation

## Running Tests

### Run All Tests

Execute all 12 tool tests in sequential order:

```bash
uv run python test_mcp_client.py
```

**Expected Output:**
- Console display with formatted test results
- Pass/fail indicators (✓/✗) for each test
- Duration timing for each test case
- Final summary with total counts
- Execution time: ~15-20 seconds

### Example Output

```
═══════════════════════════════════════════════════════════
 VALUE INVESTING MCP CLIENT - TEST SUITE
═══════════════════════════════════════════════════════════

Starting test run at: 2024-12-30 15:30:45
Test Mode: ALL TOOLS (12 tools)

✓ Client connected to server (in-memory transport)

───────────────────────────────────────────────────────────
[TOOL 0] search_ticker
Description: Search for stock ticker symbols
───────────────────────────────────────────────────────────

Test 1/2: Searching 'Apple'
  ✓ Found AAPL - Apple Inc.
  Duration: 0.45s

Test 2/2: Searching 'Microsoft'
  ✓ Found MSFT - Microsoft Corporation
  Duration: 0.38s

Summary: 2/2 passed ✓

[... Additional tools ...]

═══════════════════════════════════════════════════════════
FINAL SUMMARY
═══════════════════════════════════════════════════════════
Total Tools Tested: 12
Total Test Cases: 23
Passed: 23 ✓
Failed: 0 ✗
Total Duration: 18.7s
═══════════════════════════════════════════════════════════
```

## Test Coverage

The test suite covers all 12 tools with the following test cases:

### Calculation Tools (Tools 0-7)

| Tool ID | Tool Name | Test Cases | Description |
|---------|-----------|------------|-------------|
| 0 | search_ticker | 2 | Search for AAPL and MSFT tickers |
| 1 | calculate_owner_earnings | 2 | Calculate owner earnings for AAPL, MSFT |
| 2 | calculate_intrinsic_value | 2 | 10-year DCF valuation for both tickers |
| 3 | calculate_moat_score | 2 | Economic moat assessment (0-100) |
| 4 | calculate_margin_of_safety | 1 | Risk-adjusted buy signals |
| 5 | calculate_position_size | 2 | Modified Kelly Criterion sizing |
| 6 | calculate_buffett_indicator | 1 | Market valuation (TMC/GDP) |
| 7 | analyze_stock_complete | 2 | Comprehensive analysis combining all tools |

### Raw Data Tools (Tools 8-11)

| Tool ID | Tool Name | Test Cases | Description |
|---------|-----------|------------|-------------|
| 8 | get_financial_statements | 3 | Income statement, balance sheet, cash flow |
| 9 | get_company_info | 2 | Company profile and sector information |
| 10 | get_historical_prices | 2 | OHLCV price data with different periods |
| 11 | get_analyst_estimates | 2 | Growth estimates and price targets |

## Test Parameters

### Primary Test Tickers
- **AAPL** (Apple Inc.) - Strong moat technology company
- **MSFT** (Microsoft Corporation) - Strong moat technology company

### Portfolio Sizes for Position Sizing
- $100,000 (AAPL test)
- $250,000 (MSFT test)

### Financial Statement Types
- Income Statement (quarterly)
- Balance Sheet (annual)
- Cash Flow (quarterly)

### Price History Periods
- 1 month with daily intervals
- 1 year with weekly intervals

## Validation Rules

Each tool has specific validation rules:

### Owner Earnings (Tool 1)
- ✓ Required fields: owner_earnings_usd, quality_score, oe_to_net_income_ratio
- ✓ Quality score must be: EXCELLENT, GOOD, FAIR, or POOR
- ✓ OE/NI ratio must be ≥ 0

### Intrinsic Value (Tool 2)
- ✓ Required fields: intrinsic_value_per_share, projections, growth_rate_y1_5
- ✓ Intrinsic value must be > 0
- ✓ Must have exactly 10 projections (10-year DCF)
- ✓ Growth rate must be between 0-15%

### Moat Score (Tool 3)
- ✓ Required fields: total_score, moat_strength
- ✓ Score must be between 0-100
- ✓ Strength must be: STRONG, MEDIUM, or WEAK

### Margin of Safety (Tool 4)
- ✓ Required fields: margin_of_safety_pct, recommendation
- ✓ Recommendation must be: STRONG BUY, BUY, HOLD, or AVOID

### Position Size (Tool 5)
- ✓ Required fields: recommended_position_pct
- ✓ Position must be between 0-15% (max position limit)

### Buffett Indicator (Tool 6)
- ✓ Required fields: buffett_indicator, interpretation
- ✓ Indicator must be > 0

### Complete Analysis (Tool 7)
- ✓ Must include: owner_earnings, intrinsic_value, moat_score, margin_of_safety, final_recommendation

### Raw Data Tools (Tools 8-11)
- ✓ Financial statements: Must have ≥ 1 period
- ✓ Company info: Must have company_name, sector, industry
- ✓ Historical prices: Must have ≥ 1 data point
- ✓ Analyst estimates: Must have target_price_mean, number_of_analysts

## Troubleshooting

### Common Issues

#### API Rate Limits
**Problem:** Yahoo Finance rate limit exceeded (429 error)
**Solution:** Wait 60 seconds between test runs

```bash
# Wait 60 seconds before re-running
sleep 60 && uv run python test_mcp_client.py
```

#### Network Errors
**Problem:** Connection timeout or network unavailable
**Solution:**
- Check internet connection
- Verify Yahoo Finance is accessible
- Retry after a few minutes

#### Invalid Ticker Errors
**Problem:** Ticker not found or invalid
**Solution:**
- Verify ticker symbol is correct
- Ensure ticker is US-based (NYSE, NASDAQ, S&P 500)
- Check ticker is currently trading

#### Missing Data
**Problem:** Some fields return null/None
**Solution:**
- Some data may not be available for all companies
- Try a different ticker with more complete data
- Check Yahoo Finance website to verify data availability

#### Server Initialization Errors
**Problem:** MCP server fails to initialize
**Solution:**
```bash
# Verify server can run standalone
uv run python value_investing_server.py

# Check for missing dependencies
uv sync
```

### Debug Mode

For detailed error information, you can modify the test client to print full stack traces:

```python
# In test_mcp_client.py, modify exception handlers:
except Exception as e:
    import traceback
    traceback.print_exc()
    # ... rest of error handling
```

## Performance Expectations

### Execution Times

| Tool | Expected Duration | Notes |
|------|-------------------|-------|
| search_ticker | 0.3-0.5s | Fast SEC EDGAR search |
| calculate_owner_earnings | 1.0-1.5s | Requires financial data fetch |
| calculate_intrinsic_value | 1.2-1.8s | 10-year DCF calculation |
| calculate_moat_score | 1.5-2.0s | 10-factor assessment |
| calculate_margin_of_safety | 0.8-1.2s | Comparison calculation |
| calculate_position_size | 0.5-0.8s | Kelly Criterion math |
| calculate_buffett_indicator | 1.0-1.5s | World Bank GDP fetch |
| analyze_stock_complete | 4.0-6.0s | Runs all calculations |
| get_financial_statements | 0.8-1.2s | Yahoo Finance API call |
| get_company_info | 0.6-1.0s | Basic profile data |
| get_historical_prices | 0.8-1.5s | Price history fetch |
| get_analyst_estimates | 0.7-1.1s | Analyst data fetch |

### Total Test Suite
- **Sequential Mode**: 15-20 seconds (current implementation)
- **Slowest Tool**: analyze_stock_complete (4-6s) - runs all calculations internally

## Project Structure

```
value-investing-mcp/
├── value_investing_server.py      # Main MCP server
├── test_mcp_client.py              # Test client (this test suite)
├── test_configs.py                 # Test case configurations
├── README_TESTING.md               # This documentation
├── providers/                      # Data provider modules
│   ├── yfinance_provider.py
│   ├── worldbank_provider.py
│   ├── value_investing_provider.py
│   └── moat_scorer_provider.py
└── models/                         # Pydantic data models
    ├── value_investing_models.py
    └── moat_models.py
```

## Adding Custom Tests

### Add New Test Ticker

Edit `test_configs.py`:

```python
PRIMARY_TICKERS = {
    "AAPL": {...},
    "MSFT": {...},
    "BRK-B": {  # Add new ticker
        "name": "Berkshire Hathaway Inc.",
        "expected_moat": "STRONG",
        "sector": "Financials",
        "typical_price_range": (300, 400),
    }
}

# Add to relevant test cases
TOOL_1_TESTS = [
    {"ticker": "AAPL", "period": "TTM"},
    {"ticker": "MSFT", "period": "TTM"},
    {"ticker": "BRK-B", "period": "TTM"},  # Add here
]
```

### Add New Test Case

Edit test configurations in `test_configs.py`:

```python
# Example: Add custom discount rate test
TOOL_2_TESTS = [
    # ... existing tests ...
    {
        "ticker": "AAPL",
        "owner_earnings": None,
        "discount_rate": 0.12,  # Custom 12% discount
        "expected_projections_count": 10,
    },
]
```

## CI/CD Integration

For automated testing in CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
name: MCP Server Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          pip install uv
          uv sync
      - name: Run MCP tests
        run: uv run python test_mcp_client.py
```

## Support

For issues or questions:

1. **Server Issues**: Check `value_investing_server.py` implementation
2. **Test Failures**: Review error messages in console output
3. **Data Issues**: Verify Yahoo Finance and World Bank data availability
4. **Performance**: Expected ~15-20s total execution time

## License

This test suite is part of the value-investing-mcp project and follows the same license.
