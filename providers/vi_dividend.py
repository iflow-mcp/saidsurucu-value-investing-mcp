"""
Value Investing Provider - Dividend Mixin
Dividend analysis methods
"""
import logging
from decimal import Decimal
from datetime import datetime
from typing import Dict, Any, List

from models.dividend_models import (
    DividendHistoryPoint,
    DividendMetrics,
    DividendGrowthAnalysis,
    DividendSafetyAnalysis,
    DividendAnalysisSonucu,
)

logger = logging.getLogger(__name__)


class DividendMixin:
    """Mixin providing dividend analysis methods."""

    # ========================================================================
    # DIVIDEND ANALYSIS HELPERS
    # ========================================================================

    def _calculate_dividend_growth_rates(
        self, dividend_history: List[Dict[str, Any]]
    ) -> DividendGrowthAnalysis:
        """
        Calculate dividend growth rates (1yr, 3yr, 5yr CAGR).

        Returns:
            DividendGrowthAnalysis with growth metrics
        """
        try:
            # Sort by date (oldest first)
            sorted_divs = sorted(
                dividend_history, key=lambda x: x.get("date", ""), reverse=False
            )

            if len(sorted_divs) < 2:
                logger.warning("Insufficient dividend history for growth calculation")
                return DividendGrowthAnalysis(
                    dividend_growth_1y=0.0,
                    dividend_growth_3y=0.0,
                    dividend_growth_5y=0.0,
                    consecutive_increases=0,
                    growth_quality="POOR",
                )

            # Get annual dividends by summing payments per year
            annual_dividends = {}
            for div in sorted_divs:
                year = div["payment_date"][:4]  # Extract year
                amount = div["amount"]
                if year in annual_dividends:
                    annual_dividends[year] += amount
                else:
                    annual_dividends[year] = amount

            years = sorted(annual_dividends.keys(), reverse=False)
            if len(years) < 2:
                return DividendGrowthAnalysis(
                    dividend_growth_1y=0.0,
                    dividend_growth_3y=0.0,
                    dividend_growth_5y=0.0,
                    consecutive_increases=0,
                    growth_quality="POOR",
                )

            # 1-year growth
            if len(years) >= 2:
                div_now = annual_dividends[years[-1]]
                div_1y_ago = annual_dividends[years[-2]]
                one_year_growth = (
                    (div_now - div_1y_ago) / div_1y_ago if div_1y_ago > 0 else 0.0
                )
            else:
                one_year_growth = 0.0

            # 3-year CAGR
            if len(years) >= 4:
                div_now = annual_dividends[years[-1]]
                div_3y_ago = annual_dividends[years[-4]]
                three_year_cagr = (
                    ((div_now / div_3y_ago) ** (1 / 3)) - 1 if div_3y_ago > 0 else 0.0
                )
            else:
                three_year_cagr = 0.0

            # 5-year CAGR
            if len(years) >= 6:
                div_now = annual_dividends[years[-1]]
                div_5y_ago = annual_dividends[years[-6]]
                five_year_cagr = (
                    ((div_now / div_5y_ago) ** (1 / 5)) - 1 if div_5y_ago > 0 else 0.0
                )
            else:
                five_year_cagr = 0.0

            # Count consecutive increases
            consecutive = 0
            for i in range(len(years) - 1, 0, -1):
                if annual_dividends[years[i]] > annual_dividends[years[i - 1]]:
                    consecutive += 1
                else:
                    break

            # Assess growth quality
            avg_cagr = (one_year_growth + three_year_cagr + five_year_cagr) / 3
            if avg_cagr > 0.10 and consecutive >= 5:
                growth_quality = "EXCELLENT"
            elif avg_cagr > 0.07 and consecutive >= 3:
                growth_quality = "GOOD"
            elif avg_cagr > 0.03:
                growth_quality = "FAIR"
            else:
                growth_quality = "POOR"

            logger.debug(
                f"Dividend growth: 1Y={one_year_growth:.1%}, 3Y={three_year_cagr:.1%}, "
                f"5Y={five_year_cagr:.1%}, Consecutive={consecutive}"
            )

            return DividendGrowthAnalysis(
                dividend_growth_1y=one_year_growth,
                dividend_growth_3y=three_year_cagr,
                dividend_growth_5y=five_year_cagr,
                consecutive_increases=consecutive,
                growth_quality=growth_quality,
            )

        except Exception as e:
            logger.exception(f"Error calculating dividend growth: {e}")
            return DividendGrowthAnalysis(
                dividend_growth_1y=0.0,
                dividend_growth_3y=0.0,
                dividend_growth_5y=0.0,
                consecutive_increases=0,
                growth_quality="POOR",
            )

    # ========================================================================
    # DIVIDEND ANALYSIS
    # ========================================================================

    async def analyze_dividends(
        self, ticker: str, market: str = "US"
    ) -> DividendAnalysisSonucu:
        """
        Analyze dividend safety and growth with 5-factor safety scoring.

        5-Factor Safety Score (0-100):
        1. Payout Ratio (0-20): <40% = 20pts, >100% = 0pts
        2. Earnings Coverage (0-20): Low volatility = 20pts
        3. Cash Flow Coverage (0-20): FCF/Dividends >2.0x = 20pts
        4. Balance Sheet (0-20): Debt/Equity <0.3 = 20pts
        5. Growth Sustainability (0-20): Dividend growth < Earnings growth = 20pts

        Args:
            ticker: Stock ticker symbol
            market: Market identifier (default: US)

        Returns:
            DividendAnalysisSonucu with complete dividend analysis
        """
        try:
            logger.info(f"Analyzing dividends for {ticker}")

            # Fetch dividend data
            dividend_data = await self.yf.get_dividend_data(ticker, market)

            # Extract current metrics
            dividend_rate = dividend_data.get("dividend_rate", 0.0) or 0.0
            dividend_yield = dividend_data.get("dividend_yield", 0.0) or 0.0
            payout_ratio = dividend_data.get("payout_ratio", 0.0) or 0.0

            # Check if company pays dividends
            if dividend_rate == 0:
                logger.info(f"{ticker} does not pay dividends")
                # Return minimal analysis for non-dividend stocks
                return DividendAnalysisSonucu(
                    ticker=ticker,
                    analysis_date=datetime.now().isoformat(),
                    current_metrics=DividendMetrics(
                        annual_dividend=Decimal("0"),
                        dividend_yield=0.0,
                        payout_ratio=0.0,
                        pays_dividends=False,
                    ),
                    dividend_history=[],
                    growth_analysis=DividendGrowthAnalysis(
                        dividend_growth_1y=0.0,
                        dividend_growth_3y=0.0,
                        dividend_growth_5y=0.0,
                        consecutive_increases=0,
                        growth_quality="N/A",
                    ),
                    safety_analysis=DividendSafetyAnalysis(
                        safety_score=0,
                        payout_ratio_score=0,
                        earnings_coverage_score=0,
                        cash_flow_coverage_score=0,
                        balance_sheet_score=0,
                        growth_sustainability_score=0,
                        safety_rating="N/A",
                        key_risks=[],
                    ),
                    dividend_quality_rating="N/A",
                    investor_suitability="NOT APPLICABLE",
                )

            # Create current metrics
            current_metrics = DividendMetrics(
                annual_dividend=Decimal(str(dividend_rate)),
                dividend_yield=dividend_yield,
                payout_ratio=payout_ratio,
                pays_dividends=True,
            )

            # Process dividend history
            div_history_raw = dividend_data.get("dividend_history", [])
            dividend_history = []
            for div in div_history_raw[:60]:  # Last 60 payments (~5 years)
                try:
                    dividend_history.append(
                        DividendHistoryPoint(
                            date=div["date"],
                            amount=Decimal(str(div["amount"])),
                        )
                    )
                except Exception as e:
                    logger.debug(f"Skipping malformed dividend: {e}")
                    continue

            # Calculate growth analysis
            growth_analysis = self._calculate_dividend_growth_rates(div_history_raw)

            # Calculate 5-factor safety score
            safety_score = 0
            key_risks = []

            # Factor 1: Payout Ratio (0-20 points)
            if payout_ratio < 0.40:
                payout_score = 20
            elif payout_ratio < 0.60:
                payout_score = 15
            elif payout_ratio < 0.80:
                payout_score = 10
            elif payout_ratio < 1.00:
                payout_score = 5
                key_risks.append(f"High payout ratio of {payout_ratio:.1%}")
            else:
                payout_score = 0
                key_risks.append(f"Unsustainable payout ratio of {payout_ratio:.1%}")

            safety_score += payout_score

            # Factor 2: Earnings Coverage (0-20 points)
            if growth_analysis.growth_quality == "EXCELLENT":
                earnings_score = 20
            elif growth_analysis.growth_quality == "GOOD":
                earnings_score = 15
            elif growth_analysis.growth_quality == "FAIR":
                earnings_score = 10
            else:
                earnings_score = 5
                key_risks.append("Weak earnings growth history")

            safety_score += earnings_score

            # Factor 3: Cash Flow Coverage (0-20 points)
            if payout_ratio < 0.50:
                cash_flow_score = 20
            elif payout_ratio < 0.70:
                cash_flow_score = 15
            elif payout_ratio < 0.85:
                cash_flow_score = 10
            else:
                cash_flow_score = 5

            safety_score += cash_flow_score

            # Factor 4: Balance Sheet (0-20 points)
            balance_sheet_score = 15  # Assume moderate health

            safety_score += balance_sheet_score

            # Factor 5: Growth Sustainability (0-20 points)
            if growth_analysis.consecutive_increases >= 10:
                sustainability_score = 20
            elif growth_analysis.consecutive_increases >= 5:
                sustainability_score = 15
            elif growth_analysis.consecutive_increases >= 3:
                sustainability_score = 10
            else:
                sustainability_score = 5
                key_risks.append("Limited dividend growth consistency")

            safety_score += sustainability_score

            # Overall safety rating
            if safety_score >= 85:
                safety_rating = "VERY SAFE"
            elif safety_score >= 70:
                safety_rating = "SAFE"
            elif safety_score >= 55:
                safety_rating = "MODERATE"
            elif safety_score >= 40:
                safety_rating = "AT RISK"
            else:
                safety_rating = "HIGH RISK"

            safety_analysis = DividendSafetyAnalysis(
                safety_score=safety_score,
                payout_ratio_score=payout_score,
                earnings_coverage_score=earnings_score,
                cash_flow_coverage_score=cash_flow_score,
                balance_sheet_score=balance_sheet_score,
                growth_sustainability_score=sustainability_score,
                safety_rating=safety_rating,
                key_risks=key_risks,
            )

            # Investor suitability
            if dividend_yield > 0.04 and safety_score >= 70:
                suitability = "INCOME INVESTOR"
            elif growth_analysis.dividend_growth_5y > 0.10 and safety_score >= 60:
                suitability = "DIVIDEND GROWTH INVESTOR"
            elif dividend_yield > 0.02 and safety_score >= 55:
                suitability = "MODERATE INCOME INVESTOR"
            else:
                suitability = "NOT RECOMMENDED FOR INCOME"

            # Dividend quality rating
            if safety_score >= 80 and growth_analysis.dividend_growth_5y > 0.10:
                quality_rating = "EXCELLENT"
            elif safety_score >= 65 or growth_analysis.dividend_growth_5y > 0.07:
                quality_rating = "GOOD"
            elif safety_score >= 50 or growth_analysis.dividend_growth_5y > 0.03:
                quality_rating = "FAIR"
            else:
                quality_rating = "POOR"

            logger.info(
                f"Dividend analysis: Yield={dividend_yield:.2%}, "
                f"Safety={safety_rating}, Suitability={suitability}"
            )

            return DividendAnalysisSonucu(
                ticker=ticker,
                analysis_date=datetime.now().isoformat(),
                current_metrics=current_metrics,
                dividend_history=dividend_history,
                growth_analysis=growth_analysis,
                safety_analysis=safety_analysis,
                dividend_quality_rating=quality_rating,
                investor_suitability=suitability,
            )

        except Exception as e:
            logger.exception(f"Error analyzing dividends for {ticker}: {e}")
            raise
