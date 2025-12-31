"""
Value Investing Provider - Ownership Mixin
Ownership analysis methods
"""
import logging
from decimal import Decimal
from datetime import datetime, timedelta
from typing import Dict, Any, List

from models.ownership_models import (
    InsiderTransaction,
    InsiderActivitySummary,
    InstitutionalHolder,
    OwnershipBreakdown,
    OwnershipAnalysisSonucu,
)

logger = logging.getLogger(__name__)


class OwnershipMixin:
    """Mixin providing ownership analysis methods."""

    # ========================================================================
    # OWNERSHIP ANALYSIS HELPERS
    # ========================================================================

    def _calculate_insider_activity_summary(
        self, insider_transactions: List[Dict[str, Any]]
    ) -> InsiderActivitySummary:
        """
        Analyze 3-month insider buying/selling activity.

        Returns:
            InsiderActivitySummary with signal (STRONG BUY to STRONG SELL)
        """
        try:
            # Filter transactions from last 90 days
            cutoff_date = datetime.now() - timedelta(days=90)
            recent_transactions = []

            for txn in insider_transactions:
                txn_date_str = txn.get("Start Date", "")
                if txn_date_str:
                    try:
                        txn_date = datetime.strptime(txn_date_str.split()[0], "%Y-%m-%d")
                        if txn_date >= cutoff_date:
                            recent_transactions.append(txn)
                    except Exception:
                        continue

            # Separate buys and sells
            purchase_count = 0
            sale_count = 0
            purchase_value = Decimal("0")
            sale_value = Decimal("0")

            for txn in recent_transactions:
                shares = txn.get("Shares", 0) or 0
                value = txn.get("Value", 0) or 0
                txn_type = txn.get("Transaction", "").lower()

                if "purchase" in txn_type or "buy" in txn_type:
                    purchase_count += 1
                    purchase_value += Decimal(str(abs(value)))
                elif "sale" in txn_type or "sell" in txn_type:
                    sale_count += 1
                    sale_value += Decimal(str(abs(value)))

            # Calculate net activity
            net_activity = purchase_count - sale_count
            net_value = purchase_value - sale_value

            # Determine signal based on transaction counts and values
            if purchase_count >= 3 and net_activity > 2:
                insider_signal = "STRONG BUY"
                confidence = "HIGH"
            elif purchase_count >= 2 and net_activity > 0:
                insider_signal = "BUY"
                confidence = "MEDIUM"
            elif sale_count >= 3 and net_activity < -2:
                insider_signal = "STRONG SELL"
                confidence = "HIGH"
            elif sale_count >= 2 and net_activity < 0:
                insider_signal = "SELL"
                confidence = "MEDIUM"
            else:
                insider_signal = "NEUTRAL"
                confidence = "LOW" if (purchase_count + sale_count) < 2 else "MEDIUM"

            logger.debug(
                f"Insider activity: {purchase_count} purchases (${purchase_value:,}), "
                f"{sale_count} sales (${sale_value:,}) -> {insider_signal}"
            )

            return InsiderActivitySummary(
                total_purchases_3m=purchase_count,
                total_sales_3m=sale_count,
                net_insider_activity=net_activity,
                purchase_value_3m=purchase_value,
                sale_value_3m=sale_value,
                net_activity_value=net_value,
                insider_buying_signal=insider_signal,
                confidence_level=confidence,
            )

        except Exception as e:
            logger.exception(f"Error calculating insider activity: {e}")
            # Return neutral if error
            return InsiderActivitySummary(
                total_purchases_3m=0,
                total_sales_3m=0,
                net_insider_activity=0,
                purchase_value_3m=Decimal("0"),
                sale_value_3m=Decimal("0"),
                net_activity_value=Decimal("0"),
                insider_buying_signal="NEUTRAL",
                confidence_level="LOW",
            )

    # ========================================================================
    # OWNERSHIP ANALYSIS
    # ========================================================================

    async def analyze_ownership(
        self, ticker: str, market: str = "US"
    ) -> OwnershipAnalysisSonucu:
        """
        Analyze insider and institutional ownership patterns.

        Key metrics:
        - Insider ownership %: Optimal 5-25% (skin in the game)
        - Institutional ownership %: Optimal 50-75% (smart money)
        - Insider activity: 3-month buy/sell ratio and signal
        - Concentration risk: % held by top 3 institutions

        Args:
            ticker: Stock ticker symbol
            market: Market identifier (default: US)

        Returns:
            OwnershipAnalysisSonucu with complete ownership analysis
        """
        try:
            logger.info(f"Analyzing ownership for {ticker}")

            # Fetch ownership data
            ownership_data = await self.yf.get_ownership_data(ticker, market)

            # Extract ownership data
            insider_ownership_pct = ownership_data.get("insider_ownership_pct", 0.0) or 0.0
            institutional_ownership_pct = ownership_data.get("institutional_ownership_pct", 0.0) or 0.0
            shares_outstanding = ownership_data.get("shares_outstanding", 0) or 0
            float_shares = ownership_data.get("float_shares", 0) or 0

            # Calculate derived values
            shares_held_by_insiders = int(shares_outstanding * insider_ownership_pct) if shares_outstanding else 0
            shares_held_by_institutions = int(shares_outstanding * institutional_ownership_pct) if shares_outstanding else 0
            float_ownership_pct = (float_shares / shares_outstanding * 100) if shares_outstanding else 0.0

            # Calculate ownership quality (0-100 scale)
            quality_score = 0

            # Insider ownership scoring (0-40 points)
            if 0.05 <= insider_ownership_pct <= 0.25:
                quality_score += 40  # Optimal range
            elif 0.02 <= insider_ownership_pct < 0.05 or 0.25 < insider_ownership_pct <= 0.35:
                quality_score += 30  # Good range
            elif insider_ownership_pct > 0.35:
                quality_score += 10  # Too high (entrenchment risk)

            # Institutional ownership scoring (0-40 points)
            if 0.50 <= institutional_ownership_pct <= 0.75:
                quality_score += 40  # Optimal range
            elif 0.35 <= institutional_ownership_pct < 0.50 or 0.75 < institutional_ownership_pct <= 0.85:
                quality_score += 30  # Good range
            elif institutional_ownership_pct < 0.20:
                quality_score += 10  # Too low (under-followed)

            # Float scoring (0-20 points)
            if float_ownership_pct >= 70:
                quality_score += 20  # High liquidity
            elif float_ownership_pct >= 50:
                quality_score += 15
            elif float_ownership_pct >= 30:
                quality_score += 10

            # Assess ownership quality
            if quality_score >= 85:
                ownership_quality = "EXCELLENT"
            elif quality_score >= 70:
                ownership_quality = "GOOD"
            elif quality_score >= 50:
                ownership_quality = "FAIR"
            else:
                ownership_quality = "POOR"

            # Process insider transactions
            insider_txns_raw = ownership_data.get("insider_transactions", [])
            recent_transactions = []
            for txn in insider_txns_raw[:10]:  # Latest 10 transactions
                try:
                    # Convert Timestamp to string if needed
                    txn_date = txn.get("Start Date", "Unknown")
                    if hasattr(txn_date, 'strftime'):
                        txn_date = txn_date.strftime("%Y-%m-%d")
                    else:
                        txn_date = str(txn_date)

                    recent_transactions.append(
                        InsiderTransaction(
                            insider_name=txn.get("Insider", "Unknown"),
                            position=txn.get("Position"),
                            transaction_type=txn.get("Transaction") or txn.get("Text", "Unknown"),
                            shares=int(txn.get("Shares", 0) or 0),
                            price_per_share=(
                                Decimal(str(txn.get("Value", 0) or 0))
                                if txn.get("Value")
                                else None
                            ),
                            transaction_date=txn_date,
                        )
                    )
                except Exception as e:
                    logger.debug(f"Skipping malformed transaction: {e}")
                    continue

            # Calculate insider activity summary
            insider_summary = self._calculate_insider_activity_summary(insider_txns_raw)

            # Process institutional holders
            institutional_holders_raw = ownership_data.get("institutional_holders", [])
            top_institutions = []
            for holder in institutional_holders_raw[:10]:  # Top 10 institutions
                try:
                    # Convert Timestamp to string if needed
                    date_val = holder.get("Date Reported", "Unknown")
                    if hasattr(date_val, 'strftime'):
                        date_val = date_val.strftime("%Y-%m-%d")
                    else:
                        date_val = str(date_val)

                    top_institutions.append(
                        InstitutionalHolder(
                            holder_name=holder.get("Holder", "Unknown"),
                            shares_held=int(holder.get("Shares", 0) or 0),
                            date_reported=date_val,
                            percent_held=float(holder.get("pctHeld", 0.0) or 0.0),
                            value_held=Decimal(str(holder.get("Value", 0) or 0)),
                        )
                    )
                except Exception as e:
                    logger.debug(f"Skipping malformed holder: {e}")
                    continue

            # Process mutual fund holders
            mutualfund_holders_raw = ownership_data.get("mutualfund_holders", [])
            top_mutual_funds = []
            for holder in mutualfund_holders_raw[:10]:  # Top 10 mutual funds
                try:
                    # Convert Timestamp to string if needed
                    date_val = holder.get("Date Reported", "Unknown")
                    if hasattr(date_val, 'strftime'):
                        date_val = date_val.strftime("%Y-%m-%d")
                    else:
                        date_val = str(date_val)

                    top_mutual_funds.append(
                        InstitutionalHolder(
                            holder_name=holder.get("Holder", "Unknown"),
                            shares_held=int(holder.get("Shares", 0) or 0),
                            date_reported=date_val,
                            percent_held=float(holder.get("pctHeld", 0.0) or 0.0),
                            value_held=Decimal(str(holder.get("Value", 0) or 0)),
                        )
                    )
                except Exception as e:
                    logger.debug(f"Skipping malformed mutual fund holder: {e}")
                    continue

            # Calculate concentration risk (top 3 institutions)
            concentration_top3 = sum(h.percent_held for h in top_institutions[:3])

            # Assess concentration risk
            if concentration_top3 < 0.20:
                concentration_risk = "LOW"
            elif concentration_top3 < 0.35:
                concentration_risk = "MEDIUM"
            else:
                concentration_risk = "HIGH"

            # Create ownership breakdown with correct field names
            ownership_breakdown = OwnershipBreakdown(
                insider_ownership_pct=insider_ownership_pct,
                institutional_ownership_pct=institutional_ownership_pct,
                float_ownership_pct=float_ownership_pct,
                shares_outstanding=shares_outstanding,
                float_shares=float_shares,
                shares_held_by_insiders=shares_held_by_insiders,
                shares_held_by_institutions=shares_held_by_institutions,
                top_institutional_holders=top_institutions,
                top_mutual_fund_holders=top_mutual_funds,
                concentration_risk=concentration_risk,
                ownership_quality=ownership_quality,
            )

            # Determine investment signal based on insider activity and ownership quality
            if insider_summary.insider_buying_signal in ["STRONG BUY", "BUY"] and quality_score >= 70:
                investment_signal = "BULLISH"
            elif (
                insider_summary.insider_buying_signal in ["STRONG SELL", "SELL"] or quality_score < 40
            ):
                investment_signal = "BEARISH"
            else:
                investment_signal = "NEUTRAL"

            # Generate key insights
            key_insights = []
            if insider_summary.insider_buying_signal in ["STRONG BUY", "BUY"]:
                key_insights.append(f"Insider buying signal: {insider_summary.insider_buying_signal}")
            if ownership_quality in ["EXCELLENT", "GOOD"]:
                key_insights.append(f"Ownership quality: {ownership_quality}")
            if concentration_top3 > 0.30:
                key_insights.append(f"High concentration risk: Top 3 institutions hold {concentration_top3:.1%}")
            if institutional_ownership_pct > 0.75:
                key_insights.append("Very high institutional ownership may limit upside")

            logger.info(
                f"Ownership analysis: Quality={ownership_quality}, "
                f"Insider signal={insider_summary.insider_buying_signal}, "
                f"Investment signal={investment_signal}"
            )

            return OwnershipAnalysisSonucu(
                ticker=ticker,
                analysis_date=datetime.now().isoformat(),
                ownership_breakdown=ownership_breakdown,
                insider_activity_summary=insider_summary,
                recent_insider_transactions=recent_transactions,
                key_insights=key_insights,
                investment_signal=investment_signal,
            )

        except Exception as e:
            logger.exception(f"Error analyzing ownership for {ticker}: {e}")
            raise
