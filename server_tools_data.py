"""
Value Investing MCP Server - Data Tools Module
Tools 8-12: Financial Statements, Company Info, Historical Prices,
            Analyst Estimates, Stock Screener
"""
import logging
from datetime import datetime
from decimal import Decimal

from fastmcp.exceptions import ToolError

from models import (
    FinancialStatementSonucu,
    CompanyInfoSonucu,
    PriceDataPoint,
    HistoricalPricesSonucu,
    AnalystEstimatesSonucu,
    StockScreenerSonucu,
)

logger = logging.getLogger(__name__)


def register_data_tools(app, yf_provider):
    """Register raw data access tools (Tools 8-12)."""

    # ========================================================================
    # TOOL 8: GET FINANCIAL STATEMENTS
    # ========================================================================

    @app.tool()
    async def get_financial_statements(
        ticker: str,
        statement_type: str,
        period_type: str = "quarterly",
        market: str = "US"
    ) -> FinancialStatementSonucu:
        """
        Fetch raw financial statements (Balance Sheet, Income Statement, Cash Flow).

        This tool provides direct access to raw financial data used in value investing.

        Args:
            ticker: US stock ticker symbol (e.g., 'AAPL', 'MSFT')
            statement_type: Type of statement:
                - "balance_sheet": Assets, Liabilities, Equity
                - "income_statement": Revenue, Expenses, Net Income
                - "cash_flow": Operating, Investing, Financing Cash Flows
            period_type: "quarterly" (last 4 quarters) or "annual" (last 4 years)
            market: Market (default: "US")

        Returns:
            Raw financial statement data in structured format

        Example:
            >>> await get_financial_statements("AAPL", "income_statement", "quarterly")
            FinancialStatementSonucu(ticker="AAPL", statement_type="income_statement", ...)
        """
        try:
            logger.info(f"Tool called: get_financial_statements(ticker={ticker}, statement_type={statement_type})")

            # Fetch appropriate statement based on type
            if statement_type == "balance_sheet":
                data = await yf_provider.get_balance_sheet(ticker, period_type, market)
            elif statement_type == "income_statement":
                data = await yf_provider.get_income_statement(ticker, period_type, market)
            elif statement_type == "cash_flow":
                data = await yf_provider.get_cash_flow(ticker, period_type, market)
            else:
                raise ToolError(
                    f"Invalid statement_type: {statement_type}. "
                    "Must be 'balance_sheet', 'income_statement', or 'cash_flow'"
                )

            # Check for errors in data
            if data.get("error"):
                raise ToolError(f"Failed to fetch {statement_type}: {data['error']}")

            # Get the statement data
            statements = data.get("table", [])

            # Extract metadata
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

    # ========================================================================
    # TOOL 9: GET COMPANY INFO
    # ========================================================================

    @app.tool()
    async def get_company_info(
        ticker: str,
        market: str = "US"
    ) -> CompanyInfoSonucu:
        """
        Fetch company profile and fundamental information from Yahoo Finance.

        This tool provides company details including sector, industry, market cap, etc.

        Args:
            ticker: US stock ticker symbol (e.g., 'AAPL', 'MSFT')
            market: Market (default: "US")

        Returns:
            Company profile with comprehensive information

        Example:
            >>> await get_company_info("AAPL")
            CompanyInfoSonucu(ticker="AAPL", company_name="Apple Inc.", sector="Technology", ...)
        """
        try:
            logger.info(f"Tool called: get_company_info(ticker={ticker})")

            # Fetch company info
            data = await yf_provider.get_company_info(ticker, market)

            # Check for errors
            if data.get("error"):
                raise ToolError(f"Failed to fetch company info: {data['error']}")

            info = data

            return CompanyInfoSonucu(
                ticker=ticker,
                company_name=info.get("longName") or info.get("shortName", ticker),
                sector=info.get("sector"),
                industry=info.get("industry"),
                description=info.get("longBusinessSummary"),
                market_cap=Decimal(info["marketCap"]) if info.get("marketCap") else None,
                enterprise_value=Decimal(info["enterpriseValue"]) if info.get("enterpriseValue") else None,
                employees=info.get("fullTimeEmployees"),
                website=info.get("website"),
                address=info.get("address1"),
                phone=info.get("phone"),
                ceo=None,
                founded=None,
                exchange=info.get("exchange", ""),
                currency=info.get("currency", "USD"),
                shares_outstanding=Decimal(info["sharesOutstanding"]) if info.get("sharesOutstanding") else None,
                float_shares=Decimal(info["floatShares"]) if info.get("floatShares") else None,
                current_price=Decimal(info["currentPrice"]) if info.get("currentPrice") else None,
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

    # ========================================================================
    # TOOL 10: GET HISTORICAL PRICES
    # ========================================================================

    @app.tool()
    async def get_historical_prices(
        ticker: str,
        period: str = "1y",
        interval: str = "1d",
        market: str = "US"
    ) -> HistoricalPricesSonucu:
        """
        Fetch historical OHLCV (Open, High, Low, Close, Volume) price data.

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
            HistoricalPricesSonucu(ticker="AAPL", period="1y", interval="1d", ...)
        """
        try:
            logger.info(f"Tool called: get_historical_prices(ticker={ticker}, period={period}, interval={interval})")

            # Fetch historical data
            data = await yf_provider.get_historical_data(ticker, period=period, interval=interval, market=market)

            # Check for errors
            if data.get("error"):
                raise ToolError(f"Failed to fetch historical prices: {data['error']}")

            # Get price data
            price_data = data.get("data_points", [])

            # Convert to PriceDataPoint objects
            data_points = []
            for row in price_data:
                data_points.append(PriceDataPoint(
                    date=row.get("date", ""),
                    open=Decimal(str(row.get("open", 0))),
                    high=Decimal(str(row.get("high", 0))),
                    low=Decimal(str(row.get("low", 0))),
                    close=Decimal(str(row.get("close", 0))),
                    volume=int(row.get("volume", 0)),
                    adj_close=Decimal(str(row["adj_close"])) if row.get("adj_close") else None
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

    # ========================================================================
    # TOOL 11: GET ANALYST ESTIMATES
    # ========================================================================

    @app.tool()
    async def get_analyst_estimates(
        ticker: str,
        market: str = "US"
    ) -> AnalystEstimatesSonucu:
        """
        Fetch analyst growth estimates and price targets from Yahoo Finance.

        This tool provides analyst consensus data including price targets,
        recommendations, growth estimates, and EPS forecasts.

        Args:
            ticker: US stock ticker symbol (e.g., 'AAPL', 'MSFT')
            market: Market (default: "US")

        Returns:
            Analyst estimates including price targets, growth rates, and EPS forecasts

        Example:
            >>> await get_analyst_estimates("AAPL")
            AnalystEstimatesSonucu(ticker="AAPL", current_price=185.92, target_price_mean=210.50, ...)
        """
        try:
            logger.info(f"Tool called: get_analyst_estimates(ticker={ticker})")

            # Fetch analyst estimates
            data = await yf_provider.get_analyst_estimates(ticker, market)

            # Check for errors
            if data.get("error"):
                raise ToolError(f"Failed to fetch analyst estimates: {data['error']}")

            # Get current price for context
            try:
                current_price_data = await yf_provider.get_current_price(ticker, market)
                current_price = Decimal(str(current_price_data)) if current_price_data else None
            except Exception:
                current_price = None

            # Extract from provider structure
            price_targets = data.get("price_targets", {})
            growth_estimates = data.get("growth_estimates", {})

            # Extract LTG (Long-Term Growth) from growth estimates
            stock_trend = growth_estimates.get("stockTrend", {})
            ltg_growth = stock_trend.get("LTG")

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
                target_price_median=None,
                number_of_analysts=None,
                recommendation=None,
                recommendation_mean=None,
                revenue_growth_quarterly=None,
                revenue_growth_annual=None,
                earnings_growth_quarterly=None,
                earnings_growth_annual=None,
                earnings_growth_next_5y=Decimal(str(ltg_growth)) if ltg_growth else None,
                eps_current_year=None,
                eps_next_year=None,
                eps_current_quarter=None,
                eps_next_quarter=None,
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

    # ========================================================================
    # TOOL 12: STOCK SCREENER
    # ========================================================================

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
        Warren Buffett's value investing principles.

        Args:
            preset: Predefined filter preset. Options:
                - "value_stocks": Classic value (low P/E, high ROE, low debt)
                - "buffett_style": Buffett criteria (moat, FCF, low debt)
                - "dividend_aristocrats": Dividend growth (5yr, low payout)
                - "quality_moat": Quality companies (high ROIC, margins)
            filters: Custom filter dictionary with available filters
            limit: Maximum number of stocks to return (default: 25)
            region: Market region code (default: "US")

        Returns:
            StockScreenerSonucu with matched stocks and applied filters

        Example:
            >>> await stock_screener(preset="buffett_style", limit=10)
            StockScreenerSonucu(preset_used="buffett_style", stocks=[...], total_matches=10)
        """
        try:
            logger.info(f"Tool called: stock_screener(preset={preset}, limit={limit}, region={region})")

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
