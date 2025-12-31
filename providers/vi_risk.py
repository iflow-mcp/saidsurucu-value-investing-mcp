"""
Value Investing Provider - Risk Mixin
Risk metrics analysis methods
"""
import logging
from decimal import Decimal
from datetime import datetime
from typing import Optional

from models.risk_models import (
    GovernanceRisk,
    ShortInterestMetrics,
    VolatilityRisk,
    FinancialHealthRisk,
    RiskMetricsSonucu,
)

logger = logging.getLogger(__name__)


class RiskMixin:
    """Mixin providing risk metrics analysis methods."""

    # ========================================================================
    # RISK HELPERS
    # ========================================================================

    def _calculate_altman_z_score(
        self,
        total_assets: float,
        total_liabilities: float,
        working_capital: float,
        retained_earnings: float,
        ebit: float,
        market_cap: float,
        revenue: float,
    ) -> float:
        """
        Calculate Altman Z-Score for bankruptcy prediction.

        Formula: Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
        Where:
        X1 = Working Capital / Total Assets
        X2 = Retained Earnings / Total Assets
        X3 = EBIT / Total Assets
        X4 = Market Cap / Total Liabilities
        X5 = Revenue / Total Assets

        Interpretation:
        Z > 2.99: Safe zone (LOW solvency risk)
        1.81 < Z < 2.99: Grey zone (MODERATE risk)
        Z < 1.81: Distress zone (HIGH risk)
        Z < 1.0: CRITICAL risk

        Returns:
            Altman Z-Score as float
        """
        try:
            if total_assets == 0:
                logger.warning("Total assets is 0, cannot calculate Z-Score")
                return 0.0

            x1 = working_capital / total_assets
            x2 = retained_earnings / total_assets
            x3 = ebit / total_assets
            x4 = market_cap / total_liabilities if total_liabilities > 0 else 0
            x5 = revenue / total_assets

            z_score = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5

            logger.debug(f"Altman Z-Score: {z_score:.2f}")
            return z_score

        except Exception as e:
            logger.exception(f"Error calculating Altman Z-Score: {e}")
            return 0.0

    # ========================================================================
    # RISK METRICS ANALYSIS
    # ========================================================================

    async def analyze_risk_metrics(
        self, ticker: str, market: str = "US"
    ) -> RiskMetricsSonucu:
        """
        Analyze multi-dimensional risk profile.

        Risk Components (0-100 scale, lower is better):
        1. Governance Risk (25%): Audit, board, compensation risk scores
        2. Short Interest (15%): Squeeze potential, sentiment
        3. Volatility (25%): Beta, price range analysis
        4. Financial Health (35%): Altman Z-Score, leverage, liquidity

        Args:
            ticker: Stock ticker symbol
            market: Market identifier (default: US)

        Returns:
            RiskMetricsSonucu with complete risk assessment
        """
        try:
            logger.info(f"Analyzing risk metrics for {ticker}")

            # Fetch risk data
            risk_data = await self.yf.get_risk_metrics_data(ticker, market)

            # Get company info for additional context
            company_info = await self.yf.get_company_info(ticker, market)

            # ===== GOVERNANCE RISK =====
            audit_risk = risk_data.get("audit_risk")
            board_risk = risk_data.get("board_risk")
            compensation_risk = risk_data.get("compensation_risk")
            shareholder_risk = risk_data.get("shareholder_rights_risk")
            overall_governance = risk_data.get("overall_governance_risk")

            # Assess governance quality
            governance_scores = [
                s for s in [audit_risk, board_risk, compensation_risk, shareholder_risk]
                if s is not None
            ]
            avg_governance = sum(governance_scores) / len(governance_scores) if governance_scores else 5

            if avg_governance < 3:
                gov_quality = "EXCELLENT"
            elif avg_governance < 5:
                gov_quality = "GOOD"
            elif avg_governance < 7:
                gov_quality = "FAIR"
            else:
                gov_quality = "POOR"

            # Identify high-risk areas
            key_concerns = []
            if audit_risk and audit_risk > 7:
                key_concerns.append(f"Audit risk elevated at {audit_risk}/10")
            if board_risk and board_risk > 7:
                key_concerns.append(f"Board risk elevated at {board_risk}/10")
            if compensation_risk and compensation_risk > 7:
                key_concerns.append(f"Compensation risk elevated at {compensation_risk}/10")

            governance_risk = GovernanceRisk(
                audit_risk=audit_risk,
                board_risk=board_risk,
                compensation_risk=compensation_risk,
                shareholder_rights_risk=shareholder_risk,
                overall_governance_risk=overall_governance,
                governance_quality=gov_quality,
                key_concerns=key_concerns,
            )

            # ===== SHORT INTEREST =====
            shares_short = risk_data.get("shares_short")
            short_ratio = risk_data.get("short_ratio")
            short_pct_float = risk_data.get("short_percent_of_float")
            short_pct_outstanding = risk_data.get("short_percent_of_shares_outstanding")

            # Classify short interest level
            if short_pct_float is not None:
                if short_pct_float < 0.05:
                    short_level = "LOW"
                elif short_pct_float < 0.10:
                    short_level = "MODERATE"
                elif short_pct_float < 0.20:
                    short_level = "HIGH"
                else:
                    short_level = "EXTREME"
            else:
                short_level = "UNKNOWN"

            # Assess squeeze potential
            if short_ratio and short_pct_float:
                if short_ratio > 7 and short_pct_float > 0.15:
                    squeeze_potential = "HIGH"
                elif short_ratio > 5 or short_pct_float > 0.10:
                    squeeze_potential = "MODERATE"
                else:
                    squeeze_potential = "LOW"
            else:
                squeeze_potential = "UNKNOWN"

            # Short sentiment
            if short_pct_float is not None:
                if short_pct_float < 0.03:
                    short_sentiment = "BULLISH"
                elif short_pct_float < 0.08:
                    short_sentiment = "NEUTRAL"
                else:
                    short_sentiment = "BEARISH"
            else:
                short_sentiment = "UNKNOWN"

            short_interest = ShortInterestMetrics(
                shares_short=shares_short,
                short_ratio=short_ratio,
                short_percent_of_float=short_pct_float,
                short_percent_of_shares_outstanding=short_pct_outstanding,
                short_interest_level=short_level,
                short_squeeze_potential=squeeze_potential,
                short_sentiment=short_sentiment,
            )

            # ===== VOLATILITY RISK =====
            beta = risk_data.get("beta")
            beta_3y = company_info.get("beta3Year")
            high_52w = risk_data.get("fifty_two_week_high")
            low_52w = risk_data.get("fifty_two_week_low")
            current_price = company_info.get("currentPrice", 0.0)

            # Calculate price position
            if high_52w and low_52w and current_price:
                price_vs_high = (current_price - high_52w) / high_52w
                price_vs_low = (current_price - low_52w) / low_52w

                if abs(price_vs_high) < 0.10:
                    price_position = "NEAR HIGH"
                elif price_vs_low < 0.10:
                    price_position = "NEAR LOW"
                else:
                    price_position = "MIDDLE"
            else:
                price_vs_high = None
                price_vs_low = None
                price_position = "UNKNOWN"

            # Volatility rating
            if beta is not None:
                if beta < 0.8:
                    vol_rating = "LOW"
                elif beta < 1.2:
                    vol_rating = "MODERATE"
                else:
                    vol_rating = "HIGH"
            else:
                vol_rating = "UNKNOWN"

            volatility = VolatilityRisk(
                beta=beta,
                beta_3y=beta_3y,
                fifty_two_week_high=Decimal(str(high_52w)) if high_52w else None,
                fifty_two_week_low=Decimal(str(low_52w)) if low_52w else None,
                current_price=Decimal(str(current_price)) if current_price else None,
                price_vs_high_pct=price_vs_high,
                price_vs_low_pct=price_vs_low,
                volatility_rating=vol_rating,
                price_position=price_position,
            )

            # ===== FINANCIAL HEALTH =====
            debt_to_equity = risk_data.get("debt_to_equity")
            debt_to_assets = risk_data.get("debt_to_assets")
            current_ratio = risk_data.get("current_ratio")
            quick_ratio = risk_data.get("quick_ratio")

            # Calculate Altman Z-Score
            total_assets = risk_data.get("total_assets", 0.0) or 0.0
            total_liabilities = risk_data.get("total_liabilities", 0.0) or 0.0
            working_capital = risk_data.get("working_capital", 0.0) or 0.0
            retained_earnings = risk_data.get("retained_earnings", 0.0) or 0.0
            ebit = risk_data.get("ebit", 0.0) or 0.0
            market_cap = company_info.get("marketCap", 0.0) or 0.0
            revenue = risk_data.get("total_revenue", 0.0) or 0.0

            altman_z = self._calculate_altman_z_score(
                total_assets,
                total_liabilities,
                working_capital,
                retained_earnings,
                ebit,
                market_cap,
                revenue,
            )

            interest_coverage = risk_data.get("interest_coverage")

            # Classify leverage risk
            if debt_to_equity is not None:
                if debt_to_equity < 0.5:
                    leverage_risk = "LOW"
                elif debt_to_equity < 1.0:
                    leverage_risk = "MODERATE"
                else:
                    leverage_risk = "HIGH"
            else:
                leverage_risk = "UNKNOWN"

            # Classify liquidity risk
            if current_ratio is not None and quick_ratio is not None:
                if current_ratio > 2.0 and quick_ratio > 1.5:
                    liquidity_risk = "LOW"
                elif current_ratio < 1.5 or quick_ratio < 1.0:
                    liquidity_risk = "HIGH"
                else:
                    liquidity_risk = "MODERATE"
            else:
                liquidity_risk = "UNKNOWN"

            # Classify solvency risk
            if altman_z > 2.99:
                solvency_risk = "LOW"
            elif altman_z > 1.81:
                solvency_risk = "MODERATE"
            elif altman_z > 1.0:
                solvency_risk = "HIGH"
            elif altman_z > 0:
                solvency_risk = "CRITICAL"
            else:
                solvency_risk = "UNKNOWN"

            # Overall financial health
            risk_levels = [leverage_risk, liquidity_risk, solvency_risk]
            if "CRITICAL" in risk_levels or altman_z < 1.0:
                overall_health = "CRITICAL"
            elif "HIGH" in risk_levels:
                overall_health = "POOR"
            elif "MODERATE" in risk_levels:
                overall_health = "FAIR"
            elif all(r == "LOW" for r in risk_levels):
                overall_health = "EXCELLENT"
            else:
                overall_health = "GOOD"

            financial_health = FinancialHealthRisk(
                debt_to_equity=debt_to_equity,
                debt_to_assets=debt_to_assets,
                current_ratio=current_ratio,
                quick_ratio=quick_ratio,
                altman_z_score=altman_z,
                interest_coverage=interest_coverage,
                leverage_risk=leverage_risk,
                liquidity_risk=liquidity_risk,
                solvency_risk=solvency_risk,
                overall_financial_health=overall_health,
            )

            # ===== OVERALL RISK SCORE (0-100, lower is better) =====
            risk_score = 0

            # Governance (25 points max)
            governance_contribution = (avg_governance / 10) * 25
            risk_score += governance_contribution

            # Short Interest (15 points max)
            if short_pct_float is not None:
                short_contribution = min(short_pct_float * 100, 15)
            else:
                short_contribution = 7.5  # Neutral
            risk_score += short_contribution

            # Volatility (25 points max)
            if beta is not None:
                volatility_contribution = min(beta * 15, 25)
            else:
                volatility_contribution = 12.5  # Neutral
            risk_score += volatility_contribution

            # Financial Health (35 points max)
            if altman_z > 2.99:
                health_contribution = 5
            elif altman_z > 1.81:
                health_contribution = 15
            elif altman_z > 1.0:
                health_contribution = 25
            else:
                health_contribution = 35
            risk_score += health_contribution

            risk_score = int(min(risk_score, 100))

            # Overall risk rating
            if risk_score <= 30:
                risk_rating = "LOW RISK"
            elif risk_score <= 50:
                risk_rating = "MODERATE RISK"
            elif risk_score <= 70:
                risk_rating = "HIGH RISK"
            else:
                risk_rating = "VERY HIGH RISK"

            # Identify critical risks
            critical_risks = []
            if leverage_risk == "HIGH":
                critical_risks.append(
                    f"High leverage with Debt/Equity ratio of {debt_to_equity:.2f}"
                )
            if liquidity_risk == "HIGH":
                critical_risks.append(
                    f"Current ratio below 1.5 ({current_ratio:.2f}) indicates liquidity concerns"
                )
            if solvency_risk in ["HIGH", "CRITICAL"]:
                critical_risks.append(
                    f"Altman Z-Score of {altman_z:.2f} in {'critical' if altman_z < 1.0 else 'distress'} zone"
                )
            if any(key_concerns):
                critical_risks.extend(key_concerns)

            # Mitigating factors
            mitigating_factors = []
            if altman_z > 2.99:
                mitigating_factors.append(
                    f"Excellent Altman Z-Score of {altman_z:.2f} (well above safe zone)"
                )
            if interest_coverage and interest_coverage > 10:
                mitigating_factors.append(
                    f"Strong interest coverage at {interest_coverage:.1f}x earnings"
                )
            if short_pct_float is not None and short_pct_float < 0.05:
                mitigating_factors.append("Low short interest suggests market confidence")
            if gov_quality in ["EXCELLENT", "GOOD"]:
                mitigating_factors.append(f"{gov_quality.title()} governance overall")

            # Investor suitability
            if risk_score <= 30:
                suitability = "CONSERVATIVE"
            elif risk_score <= 50:
                suitability = "MODERATE"
            else:
                suitability = "AGGRESSIVE"

            # Key insights
            key_insights = [
                f"Overall {risk_rating.lower()} profile suitable for {suitability.lower()} investors"
            ]
            if leverage_risk == "HIGH" and solvency_risk == "LOW":
                key_insights.append(
                    "Financial leverage is high but manageable given strong solvency metrics"
                )
            if liquidity_risk == "MODERATE":
                key_insights.append("Watch liquidity metrics if economic conditions worsen")
            if len(key_concerns) > 0:
                key_insights.append(
                    f"Governance concerns in {len(key_concerns)} area(s) warrant monitoring"
                )

            logger.info(
                f"Risk analysis: Score={risk_score}/100, Rating={risk_rating}, "
                f"Z-Score={altman_z:.2f}, Suitable for {suitability} investors"
            )

            return RiskMetricsSonucu(
                ticker=ticker,
                analysis_date=datetime.now().isoformat(),
                governance_risk=governance_risk,
                short_interest=short_interest,
                volatility=volatility,
                financial_health=financial_health,
                overall_risk_score=risk_score,
                overall_risk_rating=risk_rating,
                critical_risks=critical_risks,
                mitigating_factors=mitigating_factors,
                suitable_for=suitability,
                key_insights=key_insights,
            )

        except Exception as e:
            logger.exception(f"Error analyzing risk metrics for {ticker}: {e}")
            raise
