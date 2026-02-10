"""
Value Investing MCP Server

Warren Buffett value investing MCP server for US stocks.
Provides 17 tools for comprehensive value investing analysis.

This is the main entry point that composes all tool modules.
For implementation details, see:
- server_tools_core.py: Core tools (search, OE, IV, Moat, MoS, Position, Buffett, Complete)
- server_tools_data.py: Data tools (statements, company info, prices, estimates, screener)
- server_tools_analysis.py: Analysis tools (ownership, dividend, analyst, risk)
"""
import logging
import httpx

from fastmcp import FastMCP

from providers.yfinance_provider import YahooFinanceProvider
from providers.worldbank_provider import WorldBankProvider
from providers.value_investing_provider import ValueInvestingProvider
from providers.moat_scorer_provider import MoatScorerProvider

from .server_tools_core import register_core_tools
from .server_tools_data import register_data_tools
from .server_tools_analysis import register_analysis_tools

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# FASTMCP SERVER SETUP
# ============================================================================

app = FastMCP(
    name="ValueInvestingMCP",
    instructions="""
    Warren Buffett Value Investing MCP Server for US Markets

    Provides 17 comprehensive value investing analysis tools based on Warren Buffett's methodology:

    Core Calculations (Tools 0-7):
    0. Ticker Search - Find stock tickers by company name (SEC EDGAR)
    1. Owner Earnings - True economic earnings (NI + D&A - CapEx - dWC)
    2. Intrinsic Value - 10-year DCF with conservative Buffett parameters
    3. Moat Score - Economic moat assessment (10 factors, 0-100 scale)
    4. Margin of Safety - Risk-adjusted buy signals with moat adjustment
    5. Position Sizing - Modified Kelly Criterion (max 15% position)
    6. Buffett Indicator - Market valuation (Total Market Cap / GDP)
    7. Complete Analysis - All-in-one comprehensive stock analysis

    Raw Data Access (Tools 8-11):
    8. Financial Statements - Balance Sheet, Income, Cash Flow
    9. Company Info - Profile, sector, fundamentals
    10. Historical Prices - OHLCV price data
    11. Analyst Estimates - Price targets and growth forecasts

    Consolidated Analysis Tools (Tools 12-16):
    12. Stock Screener - Filter stocks with 96 equity filters (yfscreen)
    13. Ownership Analysis - Insider & institutional ownership patterns
    14. Dividend Analysis - 5-factor dividend safety scoring
    15. Analyst Ratings - Consensus, price targets, earnings estimates
    16. Risk Metrics - Multi-dimensional risk assessment (Altman Z-Score)

    Markets: US stocks only (NASDAQ, NYSE, S&P 500)
    Data Sources: Yahoo Finance, World Bank API, yfscreen

    Usage: Call individual tools or use analyze_stock_complete for full analysis.
    """
)

# ============================================================================
# PROVIDER INITIALIZATION
# ============================================================================

# Create shared HTTP client for async operations
http_client = httpx.AsyncClient(timeout=30.0)

# Initialize providers
yf_provider = YahooFinanceProvider()
wb_provider = WorldBankProvider(http_client)
moat_scorer = MoatScorerProvider(yf_provider)
vi_provider = ValueInvestingProvider(yf_provider, wb_provider)

# Link moat scorer to value investing provider
vi_provider.moat_scorer = moat_scorer

logger.info("Value Investing MCP Server initialized")

# ============================================================================
# REGISTER ALL TOOLS
# ============================================================================

# Register core tools (Tools 0-7)
register_core_tools(app, http_client, vi_provider, moat_scorer)

# Register data tools (Tools 8-12)
register_data_tools(app, yf_provider)

# Register analysis tools (Tools 13-16)
register_analysis_tools(app, vi_provider)

logger.info("All 17 tools registered successfully")

# ============================================================================
# SERVER ENTRYPOINT
# ============================================================================

def main():
    """Main entry point for the MCP server."""
    # Run the server
    logger.info("Starting Value Investing MCP Server...")
    try:
        app.run()
    finally:
        # Cleanup
        import asyncio
        asyncio.run(http_client.aclose())
        logger.info("HTTP client closed")

if __name__ == "__main__":
    main()