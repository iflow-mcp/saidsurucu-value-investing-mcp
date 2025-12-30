"""
Value Investing Provider

Core provider implementing 6 value investing calculations:
1. Owner Earnings
2. Intrinsic Value (10-year DCF)
3. Margin of Safety
4. Position Sizing (Kelly Criterion)
5. Buffett Indicator
"""
import logging
from typing import Dict, Any, Optional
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
