"""
Value Investing MCP Server - Core Tools Module
Tools 0-7: Ticker Search, Owner Earnings, Intrinsic Value, Moat Score,
           Margin of Safety, Position Sizing, Buffett Indicator, Complete Analysis
"""
import logging
import asyncio
from typing import Optional
from datetime import datetime

from fastmcp.exceptions import ToolError

from models import (
    OwnerEarningsSonucu,
    IntrinsicValueSonucu,
    MoatScoreSonucu,
    MarginOfSafetySonucu,
    PositionSizingSonucu,
    BuffettIndicatorSonucu,
    CompleteValueAnalysisSonucu,
)

logger = logging.getLogger(__name__)


def register_core_tools(app, http_client, vi_provider, moat_scorer):
    """Register core value investing tools (Tools 0-7)."""

    # ========================================================================
    # TOOL 0: TICKER SEARCH
    # ========================================================================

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
                "User-Agent": "Value Investing MCP Server said@betaspacestudio.com",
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
                        "cik": str(item.get("cik_str", "")).zfill(10)
                    })

            # Sort by relevance (exact matches first)
            results.sort(key=lambda x: (
                not x["name"].lower().startswith(search_term),
                len(x["name"])
            ))

            logger.info(f"Found {len(results)} results for '{company_name}'")

            return {
                "query": company_name,
                "count": len(results),
                "results": results[:10]
            }

        except Exception as e:
            logger.error(f"Error in search_ticker: {e}")
            raise ToolError(f"Failed to search for ticker '{company_name}': {str(e)}")

    # ========================================================================
    # TOOL 1: OWNER EARNINGS
    # ========================================================================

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

    # ========================================================================
    # TOOL 2: INTRINSIC VALUE
    # ========================================================================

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
            owner_earnings: Pre-calculated quarterly OE (optional)
            discount_rate: Custom discount rate (optional)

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

    # ========================================================================
    # TOOL 3: MOAT SCORE
    # ========================================================================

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

    # ========================================================================
    # TOOL 4: MARGIN OF SAFETY
    # ========================================================================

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
        - STRONG BUY: Margin >= Required + 15%
        - BUY: Margin >= Required
        - HOLD: Margin >= 0% (fairly valued)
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
                f"Margin of Safety: {result.margin_of_safety_pct:.1%} -> {result.recommendation}"
            )
            return result
        except Exception as e:
            logger.error(f"Error in calculate_margin_of_safety: {e}")
            raise ToolError(f"Failed to calculate Margin of Safety for {ticker}: {str(e)}")

    # ========================================================================
    # TOOL 5: POSITION SIZING
    # ========================================================================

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

    # ========================================================================
    # TOOL 6: BUFFETT INDICATOR
    # ========================================================================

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
            logger.info(f"Buffett Indicator: {result.buffett_indicator:.1f}% -> {result.interpretation}")
            return result
        except Exception as e:
            logger.error(f"Error in calculate_buffett_indicator: {e}")
            raise ToolError(f"Failed to calculate Buffett Indicator: {str(e)}")

    # ========================================================================
    # TOOL 7: COMPLETE ANALYSIS
    # ========================================================================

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
            portfolio_size: Total portfolio value in USD (optional)

        Returns:
            Complete analysis with final recommendation and risk factors

        Example:
            >>> await analyze_stock_complete("AAPL", portfolio_size=100000)
            CompleteValueAnalysisSonucu(final_recommendation='STRONG BUY', ...)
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
