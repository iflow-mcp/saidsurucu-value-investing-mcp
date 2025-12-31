"""
Value Investing Provider - Analyst Mixin
Buffett Indicator and Analyst Ratings methods
"""
import logging
from decimal import Decimal
from datetime import datetime
from typing import Dict, Any, Optional

from models.value_investing_models import BuffettIndicatorSonucu
from models.ownership_models import (
    AnalystRatingsSonucu,
    RecommendationSummary,
    PriceTarget,
    EarningsEstimate,
    RevenueEstimate,
    GrowthEstimates,
    UpgradeDowngrade,
)

logger = logging.getLogger(__name__)


class AnalystMixin:
    """Mixin providing Buffett Indicator and Analyst Ratings methods."""

    # ========================================================================
    # BUFFETT INDICATOR
    # ========================================================================

    async def calculate_buffett_indicator(self) -> BuffettIndicatorSonucu:
        """
        Calculate Buffett Indicator: Total US Market Cap / GDP

        Uses Wilshire 5000 Total Market Index as proxy for total market cap.

        Interpretation:
        - <75%: Significantly Undervalued (Strong Buy)
        - 75-90%: Fair Value (Buy)
        - 90-115%: Moderately Overvalued (Fair)
        - 115-150%: Overvalued (Caution)
        - >150%: Significantly Overvalued (Danger)

        Returns:
            BuffettIndicatorSonucu with market valuation assessment
        """
        try:
            logger.info("Calculating Buffett Indicator")

            # Try multiple approaches to get total US market cap
            total_market_cap_billions = None

            # Approach 1: Try Wilshire 5000 Total Market Index
            try:
                w5000_info = await self.yf.get_company_info("^W5000", market="US")
                market_cap = w5000_info.get("marketCap")
                if market_cap and market_cap > 0:
                    total_market_cap_billions = float(market_cap) / 1e9
                    logger.info(f"Using Wilshire 5000 market cap: ${total_market_cap_billions:.1f}B")
            except Exception as e:
                logger.debug(f"Wilshire 5000 not available: {e}")

            # Approach 2: Estimate from S&P 500 index (covers ~80% of US market)
            if total_market_cap_billions is None:
                try:
                    gspc_info = await self.yf.get_company_info("^GSPC", market="US")
                    sp500_market_cap = gspc_info.get("marketCap")
                    if sp500_market_cap and sp500_market_cap > 0:
                        # S&P 500 is approximately 80% of total US market
                        total_market_cap_billions = (float(sp500_market_cap) / 1e9) / 0.80
                        logger.info(f"Estimated from S&P 500: ${total_market_cap_billions:.1f}B")
                except Exception as e:
                    logger.debug(f"S&P 500 estimation failed: {e}")

            # Approach 3: Use conservative estimate based on recent data (Dec 2024)
            if total_market_cap_billions is None:
                # As of late 2024, US total market cap is approximately $50-55 trillion
                total_market_cap_billions = 52000
                logger.warning(f"Using estimated market cap: ${total_market_cap_billions:.1f}B")

            # Get US GDP (use latest estimate)
            # Note: World Bank GDP API returns growth rate, not absolute GDP
            # Using 2024 estimate of ~$28 trillion
            us_gdp_billions = 28000  # US GDP estimate for 2024-2025

            # Calculate indicator
            buffett_indicator = (total_market_cap_billions / us_gdp_billions) * 100

            # Interpretation
            if buffett_indicator < 75:
                interpretation = "Significantly Undervalued"
                recommendation = "Strong Buy"
            elif buffett_indicator < 90:
                interpretation = "Fair Value"
                recommendation = "Buy"
            elif buffett_indicator < 115:
                interpretation = "Moderately Overvalued"
                recommendation = "Fair"
            elif buffett_indicator < 150:
                interpretation = "Overvalued"
                recommendation = "Caution"
            else:
                interpretation = "Significantly Overvalued"
                recommendation = "Danger"

            logger.info(f"Buffett Indicator: {buffett_indicator:.1f}% → {interpretation}")

            return BuffettIndicatorSonucu(
                total_market_cap_billions=Decimal(str(total_market_cap_billions)),
                us_gdp_billions=Decimal(str(us_gdp_billions)),
                buffett_indicator=buffett_indicator,
                interpretation=interpretation,
                recommendation=recommendation,
                analysis_date=datetime.now().isoformat(),
            )

        except Exception as e:
            logger.exception(f"Error calculating Buffett Indicator: {e}")
            raise

    # ========================================================================
    # ANALYST RATINGS ANALYSIS
    # ========================================================================

    async def analyze_analyst_ratings(
        self, ticker: str, market: str = "US"
    ) -> AnalystRatingsSonucu:
        """
        Analyze analyst consensus and price targets.

        Key metrics:
        - Recommendation consensus: Buy/Hold/Sell breakdown
        - Consensus strength: >70% in one category = STRONG
        - Price target upside: (Target - Current) / Current
        - Analyst sentiment: VERY BULLISH to VERY BEARISH

        Args:
            ticker: Stock ticker symbol
            market: Market identifier (default: US)

        Returns:
            AnalystRatingsSonucu with complete analyst analysis
        """
        try:
            logger.info(f"Analyzing analyst ratings for {ticker}")

            # Fetch analyst data
            analyst_data = await self.yf.get_analyst_data(ticker, market)

            # Get current price
            current_price = analyst_data.get("current_price", 0.0) or 0.0

            # Extract recommendation breakdown
            recommendations = analyst_data.get("recommendations", {})
            strong_buy = recommendations.get("strongBuy", 0) or 0
            buy = recommendations.get("buy", 0) or 0
            hold = recommendations.get("hold", 0) or 0
            sell = recommendations.get("sell", 0) or 0
            strong_sell = recommendations.get("strongSell", 0) or 0

            total_analysts = strong_buy + buy + hold + sell + strong_sell

            if total_analysts == 0:
                logger.warning(f"No analyst coverage for {ticker}")
                # Return minimal analysis
                return AnalystRatingsSonucu(
                    ticker=ticker,
                    analysis_date=datetime.now().isoformat(),
                    recommendation_summary=RecommendationSummary(
                        strong_buy_count=0,
                        buy_count=0,
                        hold_count=0,
                        sell_count=0,
                        strong_sell_count=0,
                        total_analysts=0,
                        consensus="NO COVERAGE",
                        consensus_strength="N/A",
                    ),
                    price_targets=PriceTarget(
                        current_price=Decimal(str(current_price)),
                        target_mean=Decimal("0"),
                        target_median=None,
                        target_high=None,
                        target_low=None,
                        upside_pct=0.0,
                        upside_median_pct=None,
                        target_range_pct=None,
                        uncertainty_level="N/A",
                    ),
                    earnings_estimates=[],
                    revenue_estimates=[],
                    growth_estimates=GrowthEstimates(growth_trajectory="N/A"),
                    recent_upgrades_downgrades=[],
                    analyst_sentiment="NO COVERAGE",
                    estimate_reliability="N/A",
                    recommendation="INSUFFICIENT DATA",
                )

            # Calculate consensus
            bullish_pct = (strong_buy + buy) / total_analysts
            bearish_pct = (sell + strong_sell) / total_analysts

            if bullish_pct > 0.70:
                consensus = "STRONG BUY"
                consensus_strength = "STRONG"
            elif bullish_pct > 0.50:
                consensus = "BUY"
                consensus_strength = "MODERATE"
            elif bearish_pct > 0.50:
                consensus = "SELL"
                consensus_strength = "MODERATE"
            elif bearish_pct > 0.30:
                consensus = "HOLD/SELL"
                consensus_strength = "WEAK"
            else:
                consensus = "HOLD"
                consensus_strength = "WEAK"

            recommendation_summary = RecommendationSummary(
                strong_buy_count=strong_buy,
                buy_count=buy,
                hold_count=hold,
                sell_count=sell,
                strong_sell_count=strong_sell,
                total_analysts=total_analysts,
                consensus=consensus,
                consensus_strength=consensus_strength,
            )

            # Extract price targets
            target_mean = analyst_data.get("target_mean_price", 0.0) or 0.0
            target_median = analyst_data.get("target_median_price")
            target_high = analyst_data.get("target_high_price")
            target_low = analyst_data.get("target_low_price")

            # Calculate upside percentages
            upside_pct = (
                (target_mean - current_price) / current_price if current_price > 0 else 0.0
            )
            upside_median_pct = (
                (target_median - current_price) / current_price if current_price > 0 and target_median else None
            )

            # Calculate target range and uncertainty level
            target_range_pct = None
            uncertainty_level = "LOW"
            if target_high and target_low and target_mean > 0:
                target_range_pct = ((target_high - target_low) / target_mean) * 100
                if target_range_pct > 40:
                    uncertainty_level = "HIGH"
                elif target_range_pct > 20:
                    uncertainty_level = "MODERATE"
                else:
                    uncertainty_level = "LOW"

            price_targets = PriceTarget(
                current_price=Decimal(str(current_price)),
                target_mean=Decimal(str(target_mean)),
                target_median=Decimal(str(target_median)) if target_median else None,
                target_high=Decimal(str(target_high)) if target_high else None,
                target_low=Decimal(str(target_low)) if target_low else None,
                upside_pct=upside_pct,
                upside_median_pct=upside_median_pct,
                target_range_pct=target_range_pct,
                uncertainty_level=uncertainty_level,
            )

            # Process earnings estimates
            earnings_est_raw = analyst_data.get("earnings_estimate", {})
            earnings_estimates = []
            for period, data in earnings_est_raw.items():
                if isinstance(data, dict):
                    try:
                        earnings_estimates.append(
                            EarningsEstimate(
                                period=period,
                                avg_estimate=data.get("avg"),
                                low_estimate=data.get("low"),
                                high_estimate=data.get("high"),
                                num_analysts=data.get("numberOfAnalysts"),
                            )
                        )
                    except Exception as e:
                        logger.debug(f"Skipping earnings estimate: {e}")

            # Process revenue estimates
            revenue_est_raw = analyst_data.get("revenue_estimate", {})
            revenue_estimates = []
            for period, data in revenue_est_raw.items():
                if isinstance(data, dict):
                    try:
                        revenue_estimates.append(
                            RevenueEstimate(
                                period=period,
                                avg_estimate=data.get("avg"),
                                low_estimate=data.get("low"),
                                high_estimate=data.get("high"),
                                num_analysts=data.get("numberOfAnalysts"),
                            )
                        )
                    except Exception as e:
                        logger.debug(f"Skipping revenue estimate: {e}")

            # Process growth estimates
            growth_est_raw = analyst_data.get("growth_estimates", {})
            growth_estimates = None
            if growth_est_raw:
                try:
                    growth_estimates = GrowthEstimates(
                        current_quarter=growth_est_raw.get("currentQuarter"),
                        next_quarter=growth_est_raw.get("nextQuarter"),
                        current_year=growth_est_raw.get("currentYear"),
                        next_year=growth_est_raw.get("nextYear"),
                        next_five_years=growth_est_raw.get("next5Years"),
                    )
                except Exception as e:
                    logger.debug(f"Error processing growth estimates: {e}")

            # Process upgrades/downgrades
            upgrades_raw = analyst_data.get("upgrades_downgrades", [])
            recent_actions = []
            for action in upgrades_raw[:10]:  # Latest 10 actions
                try:
                    recent_actions.append(
                        UpgradeDowngrade(
                            firm=action.get("Firm", "Unknown"),
                            to_grade=action.get("To Grade", "Unknown"),
                            from_grade=action.get("From Grade"),
                            action=action.get("Action", "Unknown"),
                            date=action.get("Date", "Unknown"),
                        )
                    )
                except Exception as e:
                    logger.debug(f"Skipping upgrade/downgrade: {e}")

            # Determine analyst sentiment
            if upside_pct > 0.20 and consensus_strength == "STRONG":
                sentiment = "VERY BULLISH"
            elif upside_pct > 0.10 and consensus in ["STRONG BUY", "BUY"]:
                sentiment = "BULLISH"
            elif upside_pct > -0.10:
                sentiment = "NEUTRAL"
            elif upside_pct < -0.20:
                sentiment = "VERY BEARISH"
            else:
                sentiment = "BEARISH"

            # Overall recommendation
            if sentiment == "VERY BULLISH" and consensus_strength == "STRONG":
                recommendation = "STRONG BUY - High Analyst Confidence"
            elif sentiment in ["VERY BULLISH", "BULLISH"]:
                recommendation = "BUY - Positive Analyst Outlook"
            elif sentiment == "NEUTRAL":
                recommendation = "HOLD - Mixed Analyst Views"
            else:
                recommendation = "CAUTION - Negative Analyst Sentiment"

            # Calculate estimate reliability
            if total_analysts >= 20 and target_range_pct and target_range_pct < 25:
                estimate_reliability = "HIGH"
            elif total_analysts >= 10 and target_range_pct and target_range_pct < 40:
                estimate_reliability = "MODERATE"
            else:
                estimate_reliability = "LOW"

            # Ensure growth_estimates is not None
            if growth_estimates is None:
                growth_estimates = GrowthEstimates(growth_trajectory="N/A")

            logger.info(
                f"Analyst ratings: {consensus} ({total_analysts} analysts), "
                f"Target upside={upside_pct:.1%}, Sentiment={sentiment}"
            )

            return AnalystRatingsSonucu(
                ticker=ticker,
                analysis_date=datetime.now().isoformat(),
                recommendation_summary=recommendation_summary,
                price_targets=price_targets,
                earnings_estimates=earnings_estimates,
                revenue_estimates=revenue_estimates,
                growth_estimates=growth_estimates,
                recent_upgrades_downgrades=recent_actions,
                analyst_sentiment=sentiment,
                estimate_reliability=estimate_reliability,
                recommendation=recommendation,
            )

        except Exception as e:
            logger.exception(f"Error analyzing analyst ratings for {ticker}: {e}")
            raise
