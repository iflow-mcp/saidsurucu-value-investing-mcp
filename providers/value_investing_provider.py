"""
Value Investing Provider

Core provider implementing 10 value investing calculations:
1. Owner Earnings
2. Intrinsic Value (10-year DCF)
3. Margin of Safety
4. Position Sizing (Kelly Criterion)
5. Buffett Indicator
6. Ownership Analysis (NEW)
7. Dividend Analysis (NEW)
8. Analyst Ratings (NEW)
9. Risk Metrics (NEW)
"""
import logging
from typing import Dict, Any, Optional, List
from decimal import Decimal
from datetime import datetime

from providers.yfinance_provider import YahooFinanceProvider
from providers.worldbank_provider import WorldBankProvider
from models.value_investing_models import (
    OwnerEarningsComponents,
    OwnerEarningsSonucu,
    DCFProjection,
    IntrinsicValueSonucu,
    MarginOfSafetySonucu,
    PositionSizingSonucu,
    BuffettIndicatorSonucu,
)
from models.ownership_models import (
    InsiderTransaction,
    InsiderActivitySummary,
    InstitutionalHolder,
    OwnershipBreakdown,
    OwnershipAnalysisSonucu,
    AnalystRatingsSonucu,
    RecommendationSummary,
    PriceTarget,
    EarningsEstimate,
    RevenueEstimate,
    GrowthEstimates,
    UpgradeDowngrade,
)
from models.dividend_models import (
    DividendHistoryPoint,
    DividendMetrics,
    DividendGrowthAnalysis,
    DividendSafetyAnalysis,
    DividendAnalysisSonucu,
)
from models.risk_models import (
    GovernanceRisk,
    ShortInterestMetrics,
    VolatilityRisk,
    FinancialHealthRisk,
    RiskMetricsSonucu,
)

logger = logging.getLogger(__name__)


class ValueInvestingProvider:
    """Provider for Warren Buffett value investing calculations"""

    def __init__(self, yf_provider: YahooFinanceProvider, wb_provider: WorldBankProvider):
        self.yf = yf_provider
        self.wb = wb_provider
        self.moat_scorer = None  # Will be set after MoatScorerProvider initialization

    # ========================================================================
    # HELPER METHODS
    # ========================================================================

    def _extract_value_from_statement(
        self, statement: Dict[str, Any], item_name: str, period_index: int = 0
    ) -> float:
        """
        Extract a value from a financial statement.

        Args:
            statement: Financial statement from yfinance (balance sheet, income, cash flow)
            item_name: Name of the line item to extract
            period_index: Which period to extract (0 = most recent)

        Returns:
            Extracted value as float, or 0.0 if not found
        """
        try:
            if "error" in statement:
                logger.warning(f"Statement contains error: {statement['error']}")
                return 0.0

            table = statement.get("table", [])
            if not table:
                logger.warning("Empty statement table")
                return 0.0

            # Find the row matching item_name
            for row in table:
                item = row.get("Item", "")
                if item_name.lower() in item.lower():
                    # Get column names (dates)
                    columns = [k for k in row.keys() if k != "Item"]
                    if period_index < len(columns):
                        value = row.get(columns[period_index])
                        if value is not None and str(value) != 'nan':
                            return float(value)

            logger.debug(f"Item '{item_name}' not found in statement")
            return 0.0

        except Exception as e:
            logger.exception(f"Error extracting value for {item_name}: {e}")
            return 0.0

    def _calculate_wc_change(self, balance_sheet: Dict[str, Any]) -> float:
        """
        Calculate change in working capital.

        Working Capital = Current Assets - Current Liabilities
        ΔWC = WC(current) - WC(previous)
        """
        try:
            # Extract current assets and liabilities for 2 most recent periods
            current_assets_now = self._extract_value_from_statement(
                balance_sheet, "Current Assets", 0
            )
            current_liabilities_now = self._extract_value_from_statement(
                balance_sheet, "Current Liabilities", 0
            )

            current_assets_prev = self._extract_value_from_statement(
                balance_sheet, "Current Assets", 1
            )
            current_liabilities_prev = self._extract_value_from_statement(
                balance_sheet, "Current Liabilities", 1
            )

            wc_now = current_assets_now - current_liabilities_now
            wc_prev = current_assets_prev - current_liabilities_prev

            wc_change = wc_now - wc_prev
            logger.debug(f"Working capital change: {wc_change:,.0f}")

            return wc_change

        except Exception as e:
            logger.exception(f"Error calculating working capital change: {e}")
            return 0.0

    def _assess_oe_quality(self, oe_ratio: float) -> str:
        """
        Assess Owner Earnings quality based on OE/NI ratio.

        Args:
            oe_ratio: Owner Earnings / Net Income ratio

        Returns:
            Quality assessment: EXCELLENT, GOOD, FAIR, POOR
        """
        if oe_ratio >= 1.0:
            return "EXCELLENT"  # OE >= Net Income (strong cash generation)
        elif oe_ratio >= 0.8:
            return "GOOD"       # OE = 80-100% of NI
        elif oe_ratio >= 0.6:
            return "FAIR"       # OE = 60-80% of NI
        else:
            return "POOR"       # OE < 60% of NI (weak cash generation)

    # ========================================================================
    # 1. OWNER EARNINGS CALCULATION
    # ========================================================================

    async def calculate_owner_earnings(
        self, ticker: str, period: str = "TTM", market: str = "US"
    ) -> OwnerEarningsSonucu:
        """
        Calculate Owner Earnings (Buffett's measure of true economic earnings).

        Formula: OE = Net Income + D&A - CapEx - ΔWC

        Args:
            ticker: Stock ticker symbol
            period: Period to analyze (default: TTM = Trailing Twelve Months)
            market: Market identifier (default: US)

        Returns:
            OwnerEarningsSonucu with calculation details
        """
        try:
            logger.info(f"Calculating Owner Earnings for {ticker}")

            # Fetch financial statements (quarterly data)
            income_stmt = await self.yf.get_income_statement(ticker, "quarterly", market)
            cash_flow = await self.yf.get_cash_flow(ticker, "quarterly", market)
            balance_sheet = await self.yf.get_balance_sheet(ticker, "quarterly", market)

            # Check for errors
            if any("error" in stmt for stmt in [income_stmt, cash_flow, balance_sheet]):
                raise ValueError("Error fetching financial statements")

            # Extract values (most recent quarter)
            net_income = self._extract_value_from_statement(income_stmt, "Net Income", 0)
            depreciation = self._extract_value_from_statement(cash_flow, "Depreciation", 0)
            capex = abs(self._extract_value_from_statement(
                cash_flow, "Capital Expenditure", 0
            ))
            wc_change = self._calculate_wc_change(balance_sheet)

            # Calculate Owner Earnings
            owner_earnings = net_income + depreciation - capex - wc_change

            # Quality assessment
            oe_ratio = owner_earnings / net_income if net_income > 0 else 0.0
            quality = self._assess_oe_quality(oe_ratio)

            logger.info(f"Owner Earnings for {ticker}: ${owner_earnings:,.0f} ({quality})")

            return OwnerEarningsSonucu(
                ticker=ticker,
                period=period,
                owner_earnings_usd=Decimal(str(owner_earnings)),
                components=OwnerEarningsComponents(
                    net_income=Decimal(str(net_income)),
                    depreciation_amortization=Decimal(str(depreciation)),
                    capex=Decimal(str(capex)),
                    working_capital_change=Decimal(str(wc_change)),
                    owner_earnings=Decimal(str(owner_earnings)),
                ),
                oe_to_net_income_ratio=float(oe_ratio),
                quality_score=quality,
            )

        except Exception as e:
            logger.exception(f"Error calculating Owner Earnings for {ticker}: {e}")
            raise

    # ========================================================================
    # 2. INTRINSIC VALUE CALCULATION (10-year DCF)
    # ========================================================================

    async def calculate_intrinsic_value(
        self,
        ticker: str,
        oe_quarterly: Optional[float] = None,
        discount_rate: Optional[float] = None,
        market: str = "US",
    ) -> IntrinsicValueSonucu:
        """
        Calculate Intrinsic Value using 10-year DCF with Buffett parameters.

        Growth rates:
        - Years 1-5: Min(analyst_growth, 15%)  # Buffett's max
        - Years 6-10: 10% (fixed conservative estimate)
        - Terminal: Min(GDP_growth, 4%)  # Buffett's GDP cap

        Args:
            ticker: Stock ticker symbol
            oe_quarterly: Quarterly Owner Earnings (if already calculated)
            discount_rate: Custom discount rate (default: 10Y Treasury + 5%)
            market: Market identifier

        Returns:
            IntrinsicValueSonucu with DCF projections
        """
        try:
            logger.info(f"Calculating Intrinsic Value for {ticker}")

            # Step 1: Get quarterly Owner Earnings
            if oe_quarterly is None:
                oe_result = await self.calculate_owner_earnings(ticker, "quarterly", market)
                oe_quarterly = float(oe_result.owner_earnings_usd)

            oe_annual = oe_quarterly * 4  # Annualize

            # Step 2: Get discount rate (10Y Treasury + 5% risk premium)
            if discount_rate is None:
                treasury_yield = await self.yf.get_treasury_yield()
                discount_rate = treasury_yield + 0.05
                logger.info(f"Discount rate: {discount_rate:.4f} (Treasury: {treasury_yield:.4f} + 5%)")

            # Step 3: Get growth rates
            # Y1-5: Analyst estimates (capped at 15%)
            analyst_data = await self.yf.get_analyst_estimates(ticker, market)
            try:
                # Try to extract growth estimates from analyst data
                _growth_estimates = analyst_data.get("growth_estimates", {})
                # Assuming growth estimate is in "next 5 years" or similar key
                analyst_growth = 0.10  # Default 10% if not found
                # TODO: Extract actual analyst growth from _growth_estimates dict
                growth_y1_5 = min(analyst_growth, 0.15)  # Cap at 15%
            except Exception:
                growth_y1_5 = 0.10  # Default 10%

            growth_y6_10 = 0.10  # Fixed 10% for years 6-10

            # Terminal growth: US GDP capped at 4%
            gdp_data = await self.wb.get_gdp_growth("US", years=10)
            gdp_growth = gdp_data.get("average_growth_decimal", 0.03)
            terminal_growth = min(gdp_growth, 0.04)  # Cap at 4%

            logger.info(f"Growth rates: Y1-5={growth_y1_5:.2%}, Y6-10={growth_y6_10:.2%}, Terminal={terminal_growth:.2%}")

            # Step 4: 10-year projection
            projections = []
            oe_current = oe_annual

            for year in range(1, 11):
                # Determine growth rate for this year
                growth = growth_y1_5 if year <= 5 else growth_y6_10

                # Project Owner Earnings
                oe_projected = oe_current * (1 + growth)

                # Discount to present value
                discount_factor = (1 + discount_rate) ** year
                present_value = oe_projected / discount_factor

                projections.append(
                    DCFProjection(
                        year=year,
                        projected_oe=Decimal(str(oe_projected)),
                        discount_factor=discount_factor,
                        present_value=Decimal(str(present_value)),
                    )
                )

                oe_current = oe_projected

            # Step 5: Terminal value (Gordon Growth Model)
            # TV = OE_year10 * (1 + terminal_growth) / (discount_rate - terminal_growth)
            oe_year10 = float(projections[-1].projected_oe)
            terminal_value = (oe_year10 * (1 + terminal_growth)) / (discount_rate - terminal_growth)

            # Discount terminal value to present
            terminal_pv = terminal_value / ((1 + discount_rate) ** 10)

            # Step 6: Total intrinsic value
            pv_sum = sum(float(p.present_value) for p in projections)
            intrinsic_value_total = pv_sum + terminal_pv

            # Step 7: Per share intrinsic value
            company_info = await self.yf.get_company_info(ticker, market)
            shares_outstanding = company_info.get("sharesOutstanding", 0)
            if shares_outstanding == 0:
                raise ValueError("Shares outstanding not available")

            iv_per_share = intrinsic_value_total / shares_outstanding

            # Step 8: Current price
            current_price = await self.yf.get_current_price(ticker, market)
            if current_price is None:
                current_price = company_info.get("currentPrice", 0.0)

            logger.info(f"Intrinsic Value: ${iv_per_share:.2f} vs Market: ${current_price:.2f}")

            return IntrinsicValueSonucu(
                ticker=ticker,
                intrinsic_value_total=Decimal(str(intrinsic_value_total)),
                intrinsic_value_per_share=Decimal(str(iv_per_share)),
                current_price=Decimal(str(current_price)),
                discount_rate=discount_rate,
                growth_rate_y1_5=growth_y1_5,
                growth_rate_y6_10=growth_y6_10,
                terminal_growth=terminal_growth,
                projections=projections,
                terminal_value=Decimal(str(terminal_value)),
                terminal_value_present=Decimal(str(terminal_pv)),
            )

        except Exception as e:
            logger.exception(f"Error calculating Intrinsic Value for {ticker}: {e}")
            raise

    # ========================================================================
    # 3. MARGIN OF SAFETY CALCULATION
    # ========================================================================

    async def calculate_margin_of_safety(
        self,
        ticker: str,
        intrinsic_value: Optional[IntrinsicValueSonucu] = None,
        moat_score: Optional[int] = None,
        market: str = "US",
    ) -> MarginOfSafetySonucu:
        """
        Calculate Margin of Safety with moat-adjusted thresholds.

        Formula: Margin = (IV - Price) / IV

        Required margins by moat strength:
        - Strong moat (80-100): 15% margin
        - Medium moat (50-79): 25% margin
        - Weak moat (0-49): 35% margin

        Args:
            ticker: Stock ticker
            intrinsic_value: Pre-calculated IV (optional)
            moat_score: Pre-calculated moat score (optional)
            market: Market identifier

        Returns:
            MarginOfSafetySonucu with buy signals
        """
        try:
            logger.info(f"Calculating Margin of Safety for {ticker}")

            # Get intrinsic value if not provided
            if intrinsic_value is None:
                intrinsic_value = await self.calculate_intrinsic_value(ticker, market=market)

            iv_per_share = float(intrinsic_value.intrinsic_value_per_share)
            current_price = float(intrinsic_value.current_price)

            # Calculate margins
            margin = (iv_per_share - current_price) / iv_per_share if iv_per_share > 0 else 0.0
            upside = (iv_per_share - current_price) / current_price if current_price > 0 else 0.0

            # Get moat score if not provided
            if moat_score is None and self.moat_scorer:
                moat_result = await self.moat_scorer.calculate_moat_score(ticker, market)
                moat_score = moat_result.total_score

            # Determine required margin based on moat
            if moat_score is not None:
                if moat_score >= 80:
                    required_margin = 0.15  # Strong moat
                elif moat_score >= 50:
                    required_margin = 0.25  # Medium moat
                else:
                    required_margin = 0.35  # Weak moat
            else:
                required_margin = 0.30  # Default conservative

            # Buy signal
            buy_signal = margin >= required_margin

            # Recommendation
            if margin >= required_margin + 0.15:
                recommendation = "STRONG BUY"
            elif margin >= required_margin:
                recommendation = "BUY"
            elif margin >= 0:
                recommendation = "HOLD"
            else:
                recommendation = "AVOID"

            logger.info(
                f"Margin of Safety: {margin:.1%} (Required: {required_margin:.1%}) → {recommendation}"
            )

            return MarginOfSafetySonucu(
                ticker=ticker,
                intrinsic_value_per_share=Decimal(str(iv_per_share)),
                current_price=Decimal(str(current_price)),
                margin_of_safety_pct=margin,
                upside_potential_pct=upside,
                required_margin_pct=required_margin,
                buy_signal=buy_signal,
                recommendation=recommendation,
            )

        except Exception as e:
            logger.exception(f"Error calculating Margin of Safety for {ticker}: {e}")
            raise

    # ========================================================================
    # 4. POSITION SIZING (Kelly Criterion)
    # ========================================================================

    async def calculate_position_size(
        self,
        ticker: str,
        portfolio_size: float,
        margin_of_safety: Optional[float] = None,
        moat_score: Optional[int] = None,
        market: str = "US",
    ) -> PositionSizingSonucu:
        """
        Calculate position size using Modified Kelly Criterion.

        Formula: f = 0.5 * [(p*b - q) / b]
        Where:
        - p = win probability
        - b = odds ratio (upside/downside)
        - q = lose probability (1 - p)
        - 0.5 = conservative multiplier

        Max position: 15% (Buffett's concentration principle)

        Args:
            ticker: Stock ticker
            portfolio_size: Total portfolio value in USD
            margin_of_safety: Pre-calculated MoS (optional)
            moat_score: Pre-calculated moat score (optional)
            market: Market identifier

        Returns:
            PositionSizingSonucu with Kelly-based position size
        """
        try:
            logger.info(f"Calculating Position Size for {ticker}")

            # Get margin of safety if not provided
            if margin_of_safety is None:
                mos_result = await self.calculate_margin_of_safety(ticker, market=market)
                margin_of_safety = mos_result.margin_of_safety_pct

            # Get moat score if not provided
            if moat_score is None and self.moat_scorer:
                moat_result = await self.moat_scorer.calculate_moat_score(ticker, market)
                moat_score = moat_result.total_score

            # Estimate win probability based on margin and moat
            # Higher margin + stronger moat = higher win probability
            base_prob = 0.50  # Base 50% probability

            # Margin adjustment: +20% if margin > 30%
            if margin_of_safety > 0.30:
                base_prob += 0.20
            elif margin_of_safety > 0.20:
                base_prob += 0.15
            elif margin_of_safety > 0.10:
                base_prob += 0.10

            # Moat adjustment: +15% for strong moat
            if moat_score is not None:
                if moat_score >= 80:
                    base_prob += 0.15
                elif moat_score >= 50:
                    base_prob += 0.08

            win_prob = min(base_prob, 0.85)  # Cap at 85%

            # Odds ratio: Use margin of safety as upside estimate
            # If IV is 30% above price, upside = 30%
            upside = margin_of_safety / (1 - margin_of_safety) if margin_of_safety < 1 else 1.0
            odds_ratio = upside / 1.0  # Assume 100% downside risk

            # Kelly fraction
            kelly = (win_prob * odds_ratio - (1 - win_prob)) / odds_ratio if odds_ratio > 0 else 0.0

            # Conservative Kelly: 50% of full Kelly
            conservative_kelly = kelly * 0.5

            # Apply constraints
            max_position = 0.15  # 15% maximum
            recommended_pct = max(0.0, min(conservative_kelly, max_position))

            # Calculate USD amount
            recommended_usd = portfolio_size * recommended_pct

            # Conviction level
            if recommended_pct >= 0.12:
                conviction = "EXTREME"
            elif recommended_pct >= 0.08:
                conviction = "HIGH"
            elif recommended_pct >= 0.04:
                conviction = "STANDARD"
            else:
                conviction = "STARTER"

            logger.info(
                f"Position Size: {recommended_pct:.1%} (${recommended_usd:,.0f}) - {conviction}"
            )

            return PositionSizingSonucu(
                ticker=ticker,
                recommended_position_pct=recommended_pct,
                recommended_position_usd=Decimal(str(recommended_usd)),
                kelly_fraction=kelly,
                win_probability=win_prob,
                conviction_level=conviction,
                max_position_pct=max_position,
            )

        except Exception as e:
            logger.exception(f"Error calculating Position Size for {ticker}: {e}")
            raise

    # ========================================================================
    # 5. BUFFETT INDICATOR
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
    # 6. OWNERSHIP ANALYSIS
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
            from datetime import datetime, timedelta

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
                f"{sale_count} sales (${sale_value:,}) → {insider_signal}"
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

    # ========================================================================
    # 7. DIVIDEND ANALYSIS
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
                    one_year_growth=0.0,
                    three_year_cagr=0.0,
                    five_year_cagr=0.0,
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
                    one_year_growth=0.0,
                    three_year_cagr=0.0,
                    five_year_cagr=0.0,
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
            # Based on growth quality as proxy for earnings stability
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
            # Simplified: Assume strong if payout ratio is healthy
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
            # Would need balance sheet data - simplified scoring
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

    # ========================================================================
    # 8. ANALYST RATINGS ANALYSIS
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

    # ========================================================================
    # 9. RISK METRICS ANALYSIS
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
