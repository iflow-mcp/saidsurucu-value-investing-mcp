"""
Value Investing MCP Server

Warren Buffett value investing MCP server for US stocks.
Provides 17 tools for comprehensive value investing analysis.
"""
import logging
import asyncio
import httpx
from typing import Optional
from datetime import datetime

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from providers.yfinance_provider import YahooFinanceProvider
from providers.worldbank_provider import WorldBankProvider
from providers.value_investing_provider import ValueInvestingProvider
from providers.moat_scorer_provider import MoatScorerProvider
from models import (
    # Core value investing models (Tools 1-7)
    OwnerEarningsSonucu,
    IntrinsicValueSonucu,
    MoatScoreSonucu,
    MarginOfSafetySonucu,
    PositionSizingSonucu,
    BuffettIndicatorSonucu,
    CompleteValueAnalysisSonucu,
    # Raw data access models (Tools 8-11)
    FinancialStatementSonucu,
    CompanyInfoSonucu,
    PriceDataPoint,
    HistoricalPricesSonucu,
    AnalystEstimatesSonucu,
    # New consolidated tool models (Tools 12-16)
    StockScreenerSonucu,
    OwnershipAnalysisSonucu,
    DividendAnalysisSonucu,
    AnalystRatingsSonucu,
    RiskMetricsSonucu,
)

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

    Core Calculations (Tools 1-7):
    1. Owner Earnings - True economic earnings (NI + D&A - CapEx - ΔWC)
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

    New Consolidated Tools (Tools 12-16):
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
# TOOL 0: TICKER SEARCH
# ============================================================================

@app.tool()
async def search_ticker(company_name: str) -> dict:
    """
    Search for stock ticker symbol by company name using SEC EDGAR database.

    Searches through SEC's official company ticker list and returns matching results.
    This is more reliable than other sources and has no rate limits.

    Args:
        company_name: Company name to search for (e.g., 'Apple', 'Microsoft', 'Tesla')

    Returns:
        Dictionary with search results containing ticker symbols and company info

    Example:
        >>> await search_ticker("Apple")
        {
            "query": "Apple",
            "count": 2,
            "results": [
                {
                    "ticker": "AAPL",
                    "name": "Apple Inc.",
                    "cik": "0000320193"
                },
                {
                    "ticker": "APLE",
                    "name": "Apple Hospitality REIT Inc",
                    "cik": "0001418121"
                }
            ]
        }
    """
    try:
        logger.info(f"Tool called: search_ticker(company_name={company_name})")

        # SEC EDGAR company tickers endpoint (updated regularly)
        sec_url = "https://www.sec.gov/files/company_tickers.json"

        # SEC requires a detailed User-Agent header with contact info
        headers = {
            "User-Agent": "Value Investing MCP Server contact@example.com",
            "Accept-Encoding": "gzip, deflate",
            "Host": "www.sec.gov"
        }

        response = await http_client.get(sec_url, headers=headers)
        response.raise_for_status()
        data = response.json()

        # Search through companies (case-insensitive)
        search_term = company_name.lower()
        results = []

        for item in data.values():
            company_title = item.get("title", "").lower()
            ticker = item.get("ticker", "")

            # Match company name
            if search_term in company_title:
                results.append({
                    "ticker": ticker,
                    "name": item.get("title", ""),
                    "cik": str(item.get("cik_str", "")).zfill(10)  # Format CIK with leading zeros
                })

        # Sort by relevance (exact matches first)
        results.sort(key=lambda x: (
            not x["name"].lower().startswith(search_term),  # Starts with search term
            len(x["name"])  # Shorter names first
        ))

        logger.info(f"Found {len(results)} results for '{company_name}'")

        return {
            "query": company_name,
            "count": len(results),
            "results": results[:10]  # Return top 10 results
        }

    except Exception as e:
        logger.error(f"Error in search_ticker: {e}")
        raise ToolError(f"Failed to search for ticker '{company_name}': {str(e)}")


# ============================================================================
# TOOL 1: OWNER EARNINGS
# ============================================================================

@app.tool()
async def calculate_owner_earnings(
    ticker: str,
    period: str = "TTM"
) -> OwnerEarningsSonucu:
    """
    Calculate Warren Buffett's Owner Earnings for a US stock.

    Owner Earnings = Net Income + D&A - CapEx - Working Capital Changes

    This represents the true economic earnings available to owners,
    accounting for the capital required to maintain the business.

    Args:
        ticker: US stock ticker symbol (e.g., 'AAPL', 'MSFT')
        period: Period to analyze (default: 'TTM' = Trailing Twelve Months)

    Returns:
        Detailed Owner Earnings calculation with quality assessment

    Example:
        >>> await calculate_owner_earnings("AAPL")
        OwnerEarningsSonucu(ticker='AAPL', owner_earnings_usd=95B, quality_score='EXCELLENT')
    """
    try:
        logger.info(f"Tool called: calculate_owner_earnings(ticker={ticker}, period={period})")
        result = await vi_provider.calculate_owner_earnings(ticker, period, market="US")
        logger.info(f"Owner Earnings calculated: ${result.owner_earnings_usd:,.0f}")
        return result
    except Exception as e:
        logger.error(f"Error in calculate_owner_earnings: {e}")
        raise ToolError(f"Failed to calculate Owner Earnings for {ticker}: {str(e)}")


# ============================================================================
# TOOL 2: INTRINSIC VALUE
# ============================================================================

@app.tool()
async def calculate_intrinsic_value(
    ticker: str,
    owner_earnings: Optional[float] = None,
    discount_rate: Optional[float] = None
) -> IntrinsicValueSonucu:
    """
    Calculate Intrinsic Value using 10-year Discounted Cash Flow (DCF).

    Uses Buffett's conservative growth parameters:
    - Years 1-5: Max 15% growth (capped from analyst estimates)
    - Years 6-10: Fixed 10% growth
    - Terminal: Max 4% growth (GDP-based)
    - Discount Rate: 10Y Treasury + 5% risk premium

    Args:
        ticker: US stock ticker symbol
        owner_earnings: Pre-calculated quarterly OE (optional, will calculate if not provided)
        discount_rate: Custom discount rate (optional, defaults to Treasury + 5%)

    Returns:
        Intrinsic value calculation with year-by-year DCF projections

    Example:
        >>> await calculate_intrinsic_value("AAPL")
        IntrinsicValueSonucu(intrinsic_value_per_share=$225.50, current_price=$180.00)
    """
    try:
        logger.info(f"Tool called: calculate_intrinsic_value(ticker={ticker})")
        result = await vi_provider.calculate_intrinsic_value(
            ticker, owner_earnings, discount_rate, market="US"
        )
        logger.info(
            f"Intrinsic Value: ${result.intrinsic_value_per_share:.2f} vs "
            f"Market: ${result.current_price:.2f}"
        )
        return result
    except Exception as e:
        logger.error(f"Error in calculate_intrinsic_value: {e}")
        raise ToolError(f"Failed to calculate Intrinsic Value for {ticker}: {str(e)}")


# ============================================================================
# TOOL 3: MOAT SCORE
# ============================================================================

@app.tool()
async def calculate_moat_score(ticker: str) -> MoatScoreSonucu:
    """
    Calculate Economic Moat Score (0-100) based on 10 competitive advantage factors.

    Evaluates:
    1. Pricing Power - Ability to raise prices
    2. Switching Costs - Customer lock-in
    3. Network Effects - Value from scale
    4. Intangible Assets - Patents, brands, licenses
    5. Cost Advantages - Structural cost benefits
    6. Efficient Scale - Market dynamics limiting competition
    7. ROIC - Return on invested capital
    8. Financial Strength - Balance sheet health
    9. Competitive Position - Market share
    10. Earnings Quality - Cash generation quality

    Moat Strength:
    - STRONG: 80-100 (companies like AAPL, MSFT, GOOGL)
    - MEDIUM: 50-79 (companies like KO, JNJ)
    - WEAK: 0-49 (companies like F, AA)

    Args:
        ticker: US stock ticker symbol

    Returns:
        Moat score with detailed factor-by-factor breakdown

    Example:
        >>> await calculate_moat_score("AAPL")
        MoatScoreSonucu(total_score=85, moat_strength='STRONG')
    """
    try:
        logger.info(f"Tool called: calculate_moat_score(ticker={ticker})")
        result = await moat_scorer.calculate_moat_score(ticker, market="US")
        logger.info(f"Moat Score: {result.total_score}/100 ({result.moat_strength})")
        return result
    except Exception as e:
        logger.error(f"Error in calculate_moat_score: {e}")
        raise ToolError(f"Failed to calculate Moat Score for {ticker}: {str(e)}")


# ============================================================================
# TOOL 4: MARGIN OF SAFETY
# ============================================================================

@app.tool()
async def calculate_margin_of_safety(
    ticker: str,
    intrinsic_value: Optional[float] = None,
    moat_score: Optional[int] = None
) -> MarginOfSafetySonucu:
    """
    Calculate Margin of Safety with moat-adjusted buy thresholds.

    Margin of Safety = (Intrinsic Value - Current Price) / Intrinsic Value

    Required margins by moat strength:
    - Strong Moat (80-100): 15% minimum margin
    - Medium Moat (50-79): 25% minimum margin
    - Weak Moat (0-49): 35% minimum margin

    Buy signals:
    - STRONG BUY: Margin ≥ Required + 15%
    - BUY: Margin ≥ Required
    - HOLD: Margin ≥ 0% (fairly valued)
    - AVOID: Margin < 0% (overvalued)

    Args:
        ticker: US stock ticker symbol
        intrinsic_value: Pre-calculated IV per share (optional)
        moat_score: Pre-calculated moat score (optional)

    Returns:
        Margin of safety with buy/sell recommendation

    Example:
        >>> await calculate_margin_of_safety("AAPL")
        MarginOfSafetySonucu(margin_of_safety_pct=0.202, buy_signal=True, recommendation='BUY')
    """
    try:
        logger.info(f"Tool called: calculate_margin_of_safety(ticker={ticker})")
        result = await vi_provider.calculate_margin_of_safety(
            ticker, intrinsic_value=None, moat_score=moat_score, market="US"
        )
        logger.info(
            f"Margin of Safety: {result.margin_of_safety_pct:.1%} → {result.recommendation}"
        )
        return result
    except Exception as e:
        logger.error(f"Error in calculate_margin_of_safety: {e}")
        raise ToolError(f"Failed to calculate Margin of Safety for {ticker}: {str(e)}")


# ============================================================================
# TOOL 5: POSITION SIZING
# ============================================================================

@app.tool()
async def calculate_position_size(
    ticker: str,
    portfolio_size: float,
    margin_of_safety: Optional[float] = None,
    moat_score: Optional[int] = None
) -> PositionSizingSonucu:
    """
    Calculate position size using Modified Kelly Criterion.

    Kelly Formula: f = 0.5 * [(p*b - q) / b]
    Where:
    - p = win probability (estimated from margin + moat)
    - b = odds ratio (upside/downside)
    - q = lose probability (1 - p)
    - 0.5 = conservative multiplier

    Maximum position: 15% (Buffett's concentration principle)

    Conviction Levels:
    - EXTREME: 12-15% of portfolio
    - HIGH: 8-12% of portfolio
    - STANDARD: 4-8% of portfolio
    - STARTER: 0-4% of portfolio

    Args:
        ticker: US stock ticker symbol
        portfolio_size: Total portfolio value in USD
        margin_of_safety: Pre-calculated MoS % (optional)
        moat_score: Pre-calculated moat score (optional)

    Returns:
        Recommended position size with conviction level

    Example:
        >>> await calculate_position_size("AAPL", portfolio_size=100000)
        PositionSizingSonucu(recommended_position_pct=0.10, recommended_position_usd=10000)
    """
    try:
        logger.info(f"Tool called: calculate_position_size(ticker={ticker}, portfolio=${portfolio_size:,.0f})")
        result = await vi_provider.calculate_position_size(
            ticker, portfolio_size, margin_of_safety, moat_score, market="US"
        )
        logger.info(
            f"Position Size: {result.recommended_position_pct:.1%} "
            f"(${result.recommended_position_usd:,.0f}) - {result.conviction_level}"
        )
        return result
    except Exception as e:
        logger.error(f"Error in calculate_position_size: {e}")
        raise ToolError(f"Failed to calculate Position Size for {ticker}: {str(e)}")


# ============================================================================
# TOOL 6: BUFFETT INDICATOR
# ============================================================================

@app.tool()
async def calculate_buffett_indicator() -> BuffettIndicatorSonucu:
    """
    Calculate Buffett Indicator: Total US Market Cap / GDP

    Uses Wilshire 5000 Total Market Index as proxy for total US market capitalization.

    Interpretation thresholds:
    - <75%: Significantly Undervalued (Strong Buy)
    - 75-90%: Fair Value (Buy)
    - 90-115%: Moderately Overvalued (Fair)
    - 115-150%: Overvalued (Caution)
    - >150%: Significantly Overvalued (Danger)

    Historical Context:
    - 2000 Dot-com Peak: ~140%
    - 2009 Crisis Low: ~55%
    - 2021 Peak: ~200%

    Returns:
        Market valuation assessment with interpretation

    Example:
        >>> await calculate_buffett_indicator()
        BuffettIndicatorSonucu(buffett_indicator=166.67, interpretation='Significantly Overvalued')
    """
    try:
        logger.info("Tool called: calculate_buffett_indicator()")
        result = await vi_provider.calculate_buffett_indicator()
        logger.info(f"Buffett Indicator: {result.buffett_indicator:.1f}% → {result.interpretation}")
        return result
    except Exception as e:
        logger.error(f"Error in calculate_buffett_indicator: {e}")
        raise ToolError(f"Failed to calculate Buffett Indicator: {str(e)}")


# ============================================================================
# TOOL 7: COMPLETE ANALYSIS
# ============================================================================

@app.tool()
async def analyze_stock_complete(
    ticker: str,
    portfolio_size: Optional[float] = None
) -> CompleteValueAnalysisSonucu:
    """
    Comprehensive value investing analysis combining all 6 calculations.

    Performs:
    1. Owner Earnings calculation
    2. Intrinsic Value (10-year DCF)
    3. Moat Score (10 factors)
    4. Margin of Safety
    5. Position Sizing (if portfolio_size provided)
    6. Buffett Indicator (market context)

    Executes calculations in parallel where possible for performance.

    Final Recommendation Logic:
    - STRONG BUY: Buy signal + Strong moat
    - BUY: Buy signal
    - HOLD: Positive margin but below threshold
    - AVOID: Negative margin (overvalued)

    Args:
        ticker: US stock ticker symbol
        portfolio_size: Total portfolio value in USD (optional, for position sizing)

    Returns:
        Complete analysis with final recommendation and risk factors

    Example:
        >>> await analyze_stock_complete("AAPL", portfolio_size=100000)
        CompleteValueAnalysisSonucu(
            final_recommendation='STRONG BUY',
            owner_earnings=...,
            intrinsic_value=...,
            moat_score=...,
            margin_of_safety=...,
            position_sizing=...,
            market_context=...
        )
    """
    try:
        logger.info(f"Tool called: analyze_stock_complete(ticker={ticker})")

        # Phase 1: Parallel execution of independent calculations
        oe_task = vi_provider.calculate_owner_earnings(ticker, "TTM", "US")
        moat_task = moat_scorer.calculate_moat_score(ticker, "US")
        buffett_task = vi_provider.calculate_buffett_indicator()

        oe, moat, buffett = await asyncio.gather(oe_task, moat_task, buffett_task)

        # Phase 2: Sequential (depends on OE)
        iv = await vi_provider.calculate_intrinsic_value(
            ticker, float(oe.owner_earnings_usd), market="US"
        )

        # Phase 3: Sequential (depends on IV and Moat)
        mos = await vi_provider.calculate_margin_of_safety(
            ticker, iv, moat.total_score, "US"
        )

        # Phase 4: Position sizing (if portfolio size provided)
        position = None
        if portfolio_size:
            position = await vi_provider.calculate_position_size(
                ticker, portfolio_size, mos.margin_of_safety_pct, moat.total_score, "US"
            )

        # Final recommendation logic
        if mos.buy_signal and moat.moat_strength == "STRONG":
            final_rec = "STRONG BUY"
        elif mos.buy_signal:
            final_rec = "BUY"
        elif mos.margin_of_safety_pct > 0:
            final_rec = "HOLD"
        else:
            final_rec = "AVOID"

        # Identify risk factors
        risk_factors = []
        if buffett.buffett_indicator > 150:
            risk_factors.append("High overall market valuation (Buffett Indicator >150%)")
        if moat.moat_strength == "WEAK":
            risk_factors.append("Weak competitive moat increases business risk")
        if oe.quality_score in ["FAIR", "POOR"]:
            risk_factors.append("Lower earnings quality (OE significantly below Net Income)")

        # Investment thesis
        thesis = (
            f"{moat.moat_strength.lower()} moat with "
            f"{mos.margin_of_safety_pct:.0%} margin of safety"
        )

        logger.info(f"Complete Analysis: {final_rec} - {thesis}")

        return CompleteValueAnalysisSonucu(
            ticker=ticker,
            analysis_date=datetime.now().isoformat(),
            owner_earnings=oe,
            intrinsic_value=iv,
            moat_score=moat,
            margin_of_safety=mos,
            position_sizing=position,
            market_context=buffett,
            final_recommendation=final_rec,
            risk_factors=risk_factors,
            investment_thesis=thesis,
        )

    except Exception as e:
        logger.error(f"Error in analyze_stock_complete: {e}")
        raise ToolError(f"Failed to perform complete analysis for {ticker}: {str(e)}")


# ============================================================================
# TOOL 8: GET FINANCIAL STATEMENTS (Raw Data Access)
# ============================================================================

@app.tool()
async def get_financial_statements(
    ticker: str,
    statement_type: str,
    period_type: str = "quarterly",
    market: str = "US"
) -> FinancialStatementSonucu:
    """
    Fetch raw financial statements (Balance Sheet, Income Statement, Cash Flow) from Yahoo Finance.

    This tool provides direct access to the raw financial data used in value investing calculations.

    Args:
        ticker: US stock ticker symbol (e.g., 'AAPL', 'MSFT')
        statement_type: Type of statement:
            - "balance_sheet": Assets, Liabilities, Equity
            - "income_statement": Revenue, Expenses, Net Income
            - "cash_flow": Operating, Investing, Financing Cash Flows
        period_type: Period frequency - "quarterly" (last 4 quarters) or "annual" (last 4 years)
        market: Market (default: "US")

    Returns:
        Raw financial statement data in structured format

    Example:
        >>> await get_financial_statements("AAPL", "income_statement", "quarterly")
        FinancialStatementSonucu(
            ticker="AAPL",
            statement_type="income_statement",
            statements=[
                {"period": "2024-09-28", "Total Revenue": 94930000000, "Net Income": 22956000000},
                {"period": "2024-06-29", "Total Revenue": 90753000000, "Net Income": 21744000000}
            ]
        )
    """
    try:
        logger.info(f"Tool called: get_financial_statements(ticker={ticker}, statement_type={statement_type}, period_type={period_type})")

        # Fetch appropriate statement based on type
        if statement_type == "balance_sheet":
            data = await yf_provider.get_balance_sheet(ticker, period_type, market)
        elif statement_type == "income_statement":
            data = await yf_provider.get_income_statement(ticker, period_type, market)
        elif statement_type == "cash_flow":
            data = await yf_provider.get_cash_flow(ticker, period_type, market)
        else:
            raise ToolError(f"Invalid statement_type: {statement_type}. Must be 'balance_sheet', 'income_statement', or 'cash_flow'")

        # Check for errors in data
        if data.get("error"):
            raise ToolError(f"Failed to fetch {statement_type}: {data['error']}")

        # Get the statement data (key is "table" from yfinance_provider)
        statements = data.get("table", [])

        # Extract metadata from info if available
        metadata = {
            "currency": data.get("currency", "USD"),
            "period_count": len(statements)
        }

        logger.info(f"Retrieved {len(statements)} {period_type} {statement_type} periods for {ticker}")

        return FinancialStatementSonucu(
            ticker=ticker,
            statement_type=statement_type,
            period_type=period_type,
            data_date=datetime.now().strftime("%Y-%m-%d"),
            statements=statements,
            metadata=metadata
        )

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in get_financial_statements: {e}")
        raise ToolError(f"Failed to fetch financial statements for {ticker}: {str(e)}")


# ============================================================================
# TOOL 9: GET COMPANY INFO (Raw Data Access)
# ============================================================================

@app.tool()
async def get_company_info(
    ticker: str,
    market: str = "US"
) -> CompanyInfoSonucu:
    """
    Fetch company profile and fundamental information from Yahoo Finance.

    This tool provides company details including sector, industry, market cap, employees, and more.

    Args:
        ticker: US stock ticker symbol (e.g., 'AAPL', 'MSFT')
        market: Market (default: "US")

    Returns:
        Company profile with comprehensive information

    Example:
        >>> await get_company_info("AAPL")
        CompanyInfoSonucu(
            ticker="AAPL",
            company_name="Apple Inc.",
            sector="Technology",
            industry="Consumer Electronics",
            market_cap=2800000000000,
            employees=161000,
            ...
        )
    """
    try:
        logger.info(f"Tool called: get_company_info(ticker={ticker})")

        # Fetch company info
        data = await yf_provider.get_company_info(ticker, market)

        # Check for errors
        if data.get("error"):
            raise ToolError(f"Failed to fetch company info: {data['error']}")

        # yfinance_provider returns info directly (no "data" wrapper)
        info = data

        # Extract fields with safe defaults for Optional fields
        from decimal import Decimal

        return CompanyInfoSonucu(
            ticker=ticker,
            company_name=info.get("longName") or info.get("shortName", ticker),
            sector=info.get("sector"),
            industry=info.get("industry"),
            description=info.get("longBusinessSummary"),
            market_cap=Decimal(info["marketCap"]) if "marketCap" in info and info["marketCap"] else None,
            enterprise_value=Decimal(info["enterpriseValue"]) if "enterpriseValue" in info and info["enterpriseValue"] else None,
            employees=info.get("fullTimeEmployees"),
            website=info.get("website"),
            address=info.get("address1"),
            phone=info.get("phone"),
            ceo=None,  # Not always available in basic info
            founded=None,  # Not always available in basic info
            exchange=info.get("exchange", ""),
            currency=info.get("currency", "USD"),
            shares_outstanding=Decimal(info["sharesOutstanding"]) if "sharesOutstanding" in info and info["sharesOutstanding"] else None,
            float_shares=Decimal(info["floatShares"]) if "floatShares" in info and info["floatShares"] else None,
            current_price=Decimal(info["currentPrice"]) if "currentPrice" in info and info["currentPrice"] else None,
            metadata={
                "country": info.get("country"),
                "city": info.get("city"),
                "state": info.get("state"),
                "zip": info.get("zip")
            }
        )

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in get_company_info: {e}")
        raise ToolError(f"Failed to fetch company info for {ticker}: {str(e)}")


# ============================================================================
# TOOL 10: GET HISTORICAL PRICES (Raw Data Access)
# ============================================================================

@app.tool()
async def get_historical_prices(
    ticker: str,
    period: str = "1y",
    interval: str = "1d",
    market: str = "US"
) -> HistoricalPricesSonucu:
    """
    Fetch historical OHLCV (Open, High, Low, Close, Volume) price data from Yahoo Finance.

    This tool provides historical price data with flexible time periods and intervals.

    Args:
        ticker: US stock ticker symbol (e.g., 'AAPL', 'MSFT')
        period: Time period:
            - "1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"
        interval: Data interval:
            - Intraday: "1m", "2m", "5m", "15m", "30m", "60m", "90m"
            - Daily+: "1d", "5d", "1wk", "1mo", "3mo"
        market: Market (default: "US")

    Returns:
        Historical price data with OHLCV for each period

    Example:
        >>> await get_historical_prices("AAPL", period="1y", interval="1d")
        HistoricalPricesSonucu(
            ticker="AAPL",
            period="1y",
            interval="1d",
            data_points=[
                {"date": "2024-01-02", "open": 185.64, "high": 186.95, "low": 184.35, "close": 185.92, "volume": 82488700},
                ...
            ]
        )
    """
    try:
        logger.info(f"Tool called: get_historical_prices(ticker={ticker}, period={period}, interval={interval})")

        # Fetch historical data
        data = await yf_provider.get_historical_data(ticker, period=period, interval=interval, market=market)

        # Check for errors
        if data.get("error"):
            raise ToolError(f"Failed to fetch historical prices: {data['error']}")

        # Get price data (key is "data_points" from yfinance_provider)
        price_data = data.get("data_points", [])

        # Convert to PriceDataPoint objects
        from decimal import Decimal
        data_points = []
        for row in price_data:
            data_points.append(PriceDataPoint(
                date=row.get("date", ""),
                open=Decimal(str(row.get("open", 0))),
                high=Decimal(str(row.get("high", 0))),
                low=Decimal(str(row.get("low", 0))),
                close=Decimal(str(row.get("close", 0))),
                volume=int(row.get("volume", 0)),
                adj_close=Decimal(str(row["adj_close"])) if "adj_close" in row and row["adj_close"] else None
            ))

        # Extract dates for start/end
        start_date = data_points[0].date if data_points else ""
        end_date = data_points[-1].date if data_points else ""

        logger.info(f"Retrieved {len(data_points)} price data points for {ticker}")

        return HistoricalPricesSonucu(
            ticker=ticker,
            period=period,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            data_points=data_points,
            metadata={
                "data_points_count": len(data_points),
                "timezone": "America/New_York"
            }
        )

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in get_historical_prices: {e}")
        raise ToolError(f"Failed to fetch historical prices for {ticker}: {str(e)}")


# ============================================================================
# TOOL 11: GET ANALYST ESTIMATES (Raw Data Access)
# ============================================================================

@app.tool()
async def get_analyst_estimates(
    ticker: str,
    market: str = "US"
) -> AnalystEstimatesSonucu:
    """
    Fetch analyst growth estimates and price targets from Yahoo Finance.

    This tool provides analyst consensus data including price targets, recommendations,
    growth estimates, and EPS forecasts.

    Args:
        ticker: US stock ticker symbol (e.g., 'AAPL', 'MSFT')
        market: Market (default: "US")

    Returns:
        Analyst estimates including price targets, growth rates, and EPS forecasts

    Example:
        >>> await get_analyst_estimates("AAPL")
        AnalystEstimatesSonucu(
            ticker="AAPL",
            current_price=185.92,
            target_price_mean=210.50,
            number_of_analysts=45,
            recommendation="Buy",
            earnings_growth_next_5y=0.1234,  # 12.34% annual growth
            ...
        )
    """
    try:
        logger.info(f"Tool called: get_analyst_estimates(ticker={ticker})")

        # Fetch analyst estimates
        data = await yf_provider.get_analyst_estimates(ticker, market)

        # Check for errors
        if data.get("error"):
            raise ToolError(f"Failed to fetch analyst estimates: {data['error']}")

        # Extract analyst data with safe defaults
        from decimal import Decimal

        # Get current price for context
        try:
            current_price_data = await yf_provider.get_current_price(ticker, market)
            current_price = Decimal(str(current_price_data)) if current_price_data else None
        except Exception:
            current_price = None

        # Extract from provider structure
        price_targets = data.get("price_targets", {})
        growth_estimates = data.get("growth_estimates", {})

        # Extract LTG (Long-Term Growth) from growth estimates if available
        stock_trend = growth_estimates.get("stockTrend", {})
        ltg_growth = stock_trend.get("LTG")  # May be nan or None

        # Convert nan to None
        import math
        if ltg_growth is not None and (math.isnan(ltg_growth) if isinstance(ltg_growth, float) else False):
            ltg_growth = None

        # Calculate data availability
        has_price_targets = bool(price_targets.get("mean"))
        has_growth_estimates = bool(ltg_growth)

        return AnalystEstimatesSonucu(
            ticker=ticker,
            current_price=current_price,
            target_price_mean=Decimal(str(price_targets["mean"])) if price_targets.get("mean") else None,
            target_price_low=Decimal(str(price_targets["low"])) if price_targets.get("low") else None,
            target_price_high=Decimal(str(price_targets["high"])) if price_targets.get("high") else None,
            target_price_median=None,  # Not provided by yfinance
            number_of_analysts=None,  # Not directly available
            recommendation=None,  # Not provided in this structure
            recommendation_mean=None,  # Not provided in this structure
            revenue_growth_quarterly=None,  # Not in growth_estimates
            revenue_growth_annual=None,  # Not in growth_estimates
            earnings_growth_quarterly=None,  # Not in growth_estimates
            earnings_growth_annual=None,  # Not in growth_estimates
            earnings_growth_next_5y=Decimal(str(ltg_growth)) if ltg_growth else None,
            eps_current_year=None,  # Not in growth_estimates
            eps_next_year=None,  # Not in growth_estimates
            eps_current_quarter=None,  # Not in growth_estimates
            eps_next_quarter=None,  # Not in growth_estimates
            metadata={
                "analyst_report_count": None,
                "last_updated": datetime.now().strftime("%Y-%m-%d"),
                "data_availability": {
                    "has_price_targets": has_price_targets,
                    "has_growth_estimates": has_growth_estimates,
                    "available_fields": [
                        field for field in ["target_price_mean", "target_price_low", "target_price_high", "earnings_growth_next_5y"]
                        if (price_targets.get("mean") if "price" in field else ltg_growth)
                    ]
                }
            }
        )

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in get_analyst_estimates: {e}")
        raise ToolError(f"Failed to fetch analyst estimates for {ticker}: {str(e)}")


# ============================================================================
# TOOL 12: STOCK SCREENER
# ============================================================================

@app.tool()
async def stock_screener(
    preset: str = None,
    filters: dict = None,
    limit: int = 25,
    region: str = "US"
) -> StockScreenerSonucu:
    """
    Screen stocks using 96 equity filters or predefined value investing presets.

    Uses yfscreen library to filter stocks based on fundamental metrics following
    Warren Buffett's value investing principles. Supports custom filters or presets.

    Args:
        preset: Predefined filter preset. Options:
            - "value_stocks": Classic value (low P/E, high ROE, low debt)
            - "buffett_style": Buffett criteria (moat, FCF, low debt)
            - "dividend_aristocrats": Dividend growth (5yr, low payout)
            - "quality_moat": Quality companies (high ROIC, margins)
        filters: Custom filter dictionary. Available filters include:
            - pe_ratio_max, roe_min, debt_to_equity_max
            - dividend_yield_min, payout_ratio_max
            - revenue_growth_min, earnings_growth_min
            (See StockScreenerFilters model for all 96 available filters)
        limit: Maximum number of stocks to return (default: 25)
        region: Market region code (default: "US")

    Returns:
        StockScreenerSonucu with matched stocks and applied filters

    Example:
        >>> await stock_screener(preset="buffett_style", limit=10)
        {
            "preset_used": "buffett_style",
            "filters_applied": {"pe_ratio_max": 20, "roe_min": 0.15, ...},
            "stocks": [
                {
                    "ticker": "JNJ",
                    "company_name": "Johnson & Johnson",
                    "pe_ratio": 16.5,
                    "roe": 0.28,
                    "score": 85
                },
                ...
            ],
            "total_matches": 10,
            "screened_date": "2024-01-15"
        }
    """
    try:
        logger.info(f"Tool called: stock_screener(preset={preset}, filters={filters}, limit={limit}, region={region})")

        result = await yf_provider.screen_stocks(
            filters=filters,
            preset=preset,
            limit=limit,
            region=region
        )

        return StockScreenerSonucu(**result)

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in stock_screener: {e}")
        raise ToolError(f"Failed to screen stocks: {str(e)}")


# ============================================================================
# TOOL 13: OWNERSHIP ANALYSIS
# ============================================================================

@app.tool()
async def get_ownership_analysis(ticker: str, market: str = "US") -> OwnershipAnalysisSonucu:
    """
    Analyze insider and institutional ownership patterns with investment signals.

    Examines ownership structure, insider trading activity (3-month window), and
    institutional holdings to generate buy/sell signals. Follows Buffett's principle
    of "skin in the game" and institutional validation.

    Args:
        ticker: Stock ticker symbol (e.g., 'AAPL', 'MSFT')
        market: Market identifier (default: 'US')

    Returns:
        OwnershipAnalysisSonucu with ownership breakdown and investment signals

    Example:
        >>> await get_ownership_analysis("AAPL")
        {
            "ticker": "AAPL",
            "ownership_breakdown": {
                "insider_ownership_pct": 0.07,
                "institutional_ownership_pct": 0.61,
                "float_pct": 0.99,
                "shares_outstanding": 15552752000,
                "ownership_quality": 75,
                "quality_rating": "GOOD"
            },
            "insider_activity_summary": {
                "total_bought_shares": 125000,
                "total_sold_shares": 50000,
                "buy_sell_ratio": 2.5,
                "insider_signal": "BUY"
            },
            "top_institutional_holders": [
                {
                    "name": "Vanguard Group Inc",
                    "shares": 1290933824,
                    "pct_held": 0.083
                },
                ...
            ],
            "investment_signal": "BULLISH",
            "analysis_date": "2024-01-15"
        }
    """
    try:
        logger.info(f"Tool called: get_ownership_analysis(ticker={ticker}, market={market})")

        result = await vi_provider.analyze_ownership(ticker=ticker, market=market)

        return result

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in get_ownership_analysis: {e}")
        raise ToolError(f"Failed to analyze ownership for {ticker}: {str(e)}")


# ============================================================================
# TOOL 14: DIVIDEND ANALYSIS
# ============================================================================

@app.tool()
async def get_dividend_analysis(ticker: str, market: str = "US") -> DividendAnalysisSonucu:
    """
    Analyze dividend safety and growth with 5-factor safety scoring (0-100 scale).

    Evaluates dividend sustainability using 5 key factors: payout ratio, earnings
    coverage, cash flow coverage, balance sheet strength, and growth sustainability.
    Provides investor suitability recommendations.

    Args:
        ticker: Stock ticker symbol (e.g., 'JNJ', 'KO', 'PG')
        market: Market identifier (default: 'US')

    Returns:
        DividendAnalysisSonucu with safety score, growth metrics, and suitability

    Example:
        >>> await get_dividend_analysis("JNJ")
        {
            "ticker": "JNJ",
            "dividend_metrics": {
                "current_yield": 0.029,
                "dividend_rate": 4.68,
                "payout_ratio": 0.52,
                "ex_dividend_date": "2024-02-26",
                "payment_date": "2024-03-12"
            },
            "dividend_growth": {
                "growth_1yr": 0.055,
                "growth_3yr_cagr": 0.061,
                "growth_5yr_cagr": 0.059,
                "consecutive_increases": 62,
                "growth_quality": "EXCELLENT"
            },
            "dividend_safety": {
                "safety_score": 82,
                "payout_ratio_score": 18,
                "earnings_coverage_score": 17,
                "cash_flow_coverage_score": 19,
                "balance_sheet_score": 16,
                "growth_sustainability_score": 12,
                "safety_rating": "VERY SAFE"
            },
            "investor_suitability": "INCOME INVESTOR",
            "analysis_date": "2024-01-15"
        }
    """
    try:
        logger.info(f"Tool called: get_dividend_analysis(ticker={ticker}, market={market})")

        result = await vi_provider.analyze_dividends(ticker=ticker, market=market)

        return result

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in get_dividend_analysis: {e}")
        raise ToolError(f"Failed to analyze dividends for {ticker}: {str(e)}")


# ============================================================================
# TOOL 15: ANALYST RATINGS
# ============================================================================

@app.tool()
async def get_analyst_ratings(ticker: str, market: str = "US") -> AnalystRatingsSonucu:
    """
    Analyze analyst consensus, price targets, and earnings estimates.

    Aggregates Wall Street analyst recommendations, price targets, and forward
    earnings/revenue estimates. Calculates consensus strength and sentiment.

    Args:
        ticker: Stock ticker symbol (e.g., 'AAPL', 'MSFT')
        market: Market identifier (default: 'US')

    Returns:
        AnalystRatingsSonucu with consensus, targets, estimates, and sentiment

    Example:
        >>> await get_analyst_ratings("AAPL")
        {
            "ticker": "AAPL",
            "current_price": 185.50,
            "recommendation_summary": {
                "strong_buy": 18,
                "buy": 25,
                "hold": 7,
                "sell": 1,
                "strong_sell": 0,
                "total_analysts": 51,
                "consensus": "BUY",
                "consensus_strength": "STRONG"
            },
            "price_targets": {
                "mean": 205.30,
                "median": 200.00,
                "high": 250.00,
                "low": 170.00,
                "upside_pct": 0.107
            },
            "earnings_estimates": {
                "current_quarter": 1.52,
                "next_quarter": 1.61,
                "current_year": 6.15,
                "next_year": 6.72
            },
            "revenue_estimates": {
                "current_quarter": 118500000000,
                "next_quarter": 123200000000,
                "current_year": 385000000000,
                "next_year": 411000000000
            },
            "growth_estimates": {
                "next_5_years_annual": 0.095,
                "past_5_years_annual": 0.112
            },
            "analyst_sentiment": "BULLISH",
            "recommendation": "Consider buying on pullbacks to $200 target",
            "analysis_date": "2024-01-15"
        }
    """
    try:
        logger.info(f"Tool called: get_analyst_ratings(ticker={ticker}, market={market})")

        result = await vi_provider.analyze_analyst_ratings(ticker=ticker, market=market)

        return result

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in get_analyst_ratings: {e}")
        raise ToolError(f"Failed to analyze analyst ratings for {ticker}: {str(e)}")


# ============================================================================
# TOOL 16: RISK METRICS
# ============================================================================

@app.tool()
async def get_risk_metrics(ticker: str, market: str = "US") -> RiskMetricsSonucu:
    """
    Multi-dimensional risk assessment with Altman Z-Score bankruptcy prediction.

    Evaluates 4 risk dimensions: governance (25%), short interest (15%), volatility
    (25%), and financial health (35%). Calculates Altman Z-Score for solvency risk.
    Overall risk score: 0-100 (lower is better).

    Args:
        ticker: Stock ticker symbol (e.g., 'AAPL', 'TSLA')
        market: Market identifier (default: 'US')

    Returns:
        RiskMetricsSonucu with comprehensive risk assessment and suitability

    Example:
        >>> await get_risk_metrics("AAPL")
        {
            "ticker": "AAPL",
            "governance_risk": {
                "audit_risk": 1,
                "board_risk": 1,
                "compensation_risk": 1,
                "shareholder_rights_risk": 1,
                "overall_governance_risk": 10,
                "governance_quality": "EXCELLENT"
            },
            "short_interest": {
                "shares_short": 95234000,
                "short_ratio": 1.2,
                "short_percent_of_float": 0.006,
                "short_percent_of_shares": 0.006,
                "squeeze_potential": "LOW",
                "short_sentiment": "NEUTRAL"
            },
            "volatility": {
                "beta": 1.28,
                "week_52_high": 199.62,
                "week_52_low": 164.08,
                "current_price": 185.50,
                "range_position": 0.60,
                "volatility_rating": "MODERATE"
            },
            "financial_health": {
                "altman_z_score": 4.82,
                "debt_to_equity": 1.78,
                "current_ratio": 0.98,
                "quick_ratio": 0.82,
                "leverage_risk": "MODERATE",
                "liquidity_risk": "LOW",
                "solvency_risk": "LOW"
            },
            "overall_risk_score": 28,
            "risk_rating": "LOW RISK",
            "suitable_for": "MODERATE",
            "analysis_date": "2024-01-15"
        }
    """
    try:
        logger.info(f"Tool called: get_risk_metrics(ticker={ticker}, market={market})")

        result = await vi_provider.analyze_risk_metrics(ticker=ticker, market=market)

        return result

    except ToolError:
        raise
    except Exception as e:
        logger.error(f"Error in get_risk_metrics: {e}")
        raise ToolError(f"Failed to analyze risk metrics for {ticker}: {str(e)}")


# ============================================================================
# SERVER ENTRYPOINT
# ============================================================================

if __name__ == "__main__":
    # Run the server
    logger.info("Starting Value Investing MCP Server...")
    try:
        app.run()
    finally:
        # Cleanup
        import asyncio
        asyncio.run(http_client.aclose())
        logger.info("HTTP client closed")
