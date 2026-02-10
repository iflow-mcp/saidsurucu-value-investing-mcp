"""
Value Investing MCP Server - Analysis Tools Module
Tools 13-16: Ownership Analysis, Dividend Analysis, Analyst Ratings, Risk Metrics
"""
import logging

from fastmcp.exceptions import ToolError

from models import (
    OwnershipAnalysisSonucu,
    DividendAnalysisSonucu,
    AnalystRatingsSonucu,
    RiskMetricsSonucu,
)

logger = logging.getLogger(__name__)


def register_analysis_tools(app, vi_provider):
    """Register analysis tools (Tools 13-16)."""

    # ========================================================================
    # TOOL 13: OWNERSHIP ANALYSIS
    # ========================================================================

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
            OwnershipAnalysisSonucu(
                ticker="AAPL",
                ownership_breakdown={...},
                insider_activity_summary={...},
                investment_signal="BULLISH"
            )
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

    # ========================================================================
    # TOOL 14: DIVIDEND ANALYSIS
    # ========================================================================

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
            DividendAnalysisSonucu(
                ticker="JNJ",
                dividend_metrics={...},
                dividend_safety={safety_score: 82, safety_rating: "VERY SAFE"},
                investor_suitability="INCOME INVESTOR"
            )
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

    # ========================================================================
    # TOOL 15: ANALYST RATINGS
    # ========================================================================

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
            AnalystRatingsSonucu(
                ticker="AAPL",
                recommendation_summary={consensus: "BUY", consensus_strength: "STRONG"},
                price_targets={mean: 205.30, upside_pct: 0.107},
                analyst_sentiment="BULLISH"
            )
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

    # ========================================================================
    # TOOL 16: RISK METRICS
    # ========================================================================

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
            RiskMetricsSonucu(
                ticker="AAPL",
                governance_risk={governance_quality: "EXCELLENT"},
                financial_health={altman_z_score: 4.82, solvency_risk: "LOW"},
                overall_risk_score=28,
                risk_rating="LOW RISK",
                suitable_for="MODERATE"
            )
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
