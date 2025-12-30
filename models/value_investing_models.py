"""
Value Investing Models

Pydantic models for 7 core value investing calculations:
1. Owner Earnings
2. Intrinsic Value (10-year DCF)
3. Moat Score
4. Margin of Safety
5. Position Sizing
6. Buffett Indicator
7. Complete Analysis
"""
from pydantic import BaseModel, Field, ConfigDict, field_serializer
from typing import Optional, List, Dict, Any
from decimal import Decimal


# ============================================================================
# 1. OWNER EARNINGS MODELS
# ============================================================================

class OwnerEarningsComponents(BaseModel):
    """Breakdown of Owner Earnings calculation components"""
    net_income: Decimal = Field(description="Net Income from income statement")
    depreciation_amortization: Decimal = Field(description="D&A from cash flow statement")
    capex: Decimal = Field(description="Capital Expenditure (absolute value)")
    working_capital_change: Decimal = Field(description="Change in Working Capital")
    owner_earnings: Decimal = Field(description="Final Owner Earnings = NI + D&A - CapEx - ΔWC")

    @field_serializer('net_income', 'depreciation_amortization', 'capex', 'working_capital_change', 'owner_earnings')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)


class OwnerEarningsSonucu(BaseModel):
    """Owner Earnings calculation result"""
    ticker: str = Field(description="Stock ticker symbol")
    period: str = Field(description="Period analyzed (e.g., 'TTM', 'Q1 2024')")
    owner_earnings_usd: Decimal = Field(description="Owner Earnings in USD")
    components: OwnerEarningsComponents = Field(description="Detailed breakdown of calculation")
    oe_to_net_income_ratio: float = Field(description="OE / Net Income ratio")
    quality_score: str = Field(description="Quality assessment: EXCELLENT, GOOD, FAIR, POOR")

    @field_serializer('owner_earnings_usd')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "period": "TTM",
                "owner_earnings_usd": 95000000000,
                "components": {
                    "net_income": 100000000000,
                    "depreciation_amortization": 12000000000,
                    "capex": 10000000000,
                    "working_capital_change": 7000000000,
                    "owner_earnings": 95000000000
                },
                "oe_to_net_income_ratio": 0.95,
                "quality_score": "EXCELLENT"
            }
        }
    )


# ============================================================================
# 2. INTRINSIC VALUE MODELS (10-year DCF)
# ============================================================================

class DCFProjection(BaseModel):
    """Single year projection in DCF model"""
    year: int = Field(description="Year number (1-10)")
    projected_oe: Decimal = Field(description="Projected Owner Earnings for this year")
    discount_factor: float = Field(description="(1 + discount_rate) ^ year")
    present_value: Decimal = Field(description="Projected OE / discount_factor")

    @field_serializer('projected_oe', 'present_value')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)


class IntrinsicValueSonucu(BaseModel):
    """Intrinsic Value calculation using 10-year DCF"""
    ticker: str
    intrinsic_value_total: Decimal = Field(description="Total intrinsic value (USD)")
    intrinsic_value_per_share: Decimal = Field(description="Intrinsic value per share")
    current_price: Decimal = Field(description="Current market price per share")
    discount_rate: float = Field(description="Discount rate used (10Y Treasury + 5% risk premium)")
    growth_rate_y1_5: float = Field(description="Growth rate for years 1-5 (max 15%)")
    growth_rate_y6_10: float = Field(description="Growth rate for years 6-10 (fixed 10%)")
    terminal_growth: float = Field(description="Terminal growth rate (GDP capped at 4%)")
    projections: List[DCFProjection] = Field(description="Year-by-year projections")
    terminal_value: Decimal = Field(description="Terminal value at year 10")
    terminal_value_present: Decimal = Field(description="Terminal value discounted to present")

    @field_serializer('intrinsic_value_total', 'intrinsic_value_per_share', 'current_price', 'terminal_value', 'terminal_value_present')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "intrinsic_value_total": 3500000000000,
                "intrinsic_value_per_share": 225.50,
                "current_price": 180.00,
                "discount_rate": 0.091,
                "growth_rate_y1_5": 0.12,
                "growth_rate_y6_10": 0.10,
                "terminal_growth": 0.03,
                "projections": [],
                "terminal_value": 2000000000000,
                "terminal_value_present": 850000000000
            }
        }
    )


# ============================================================================
# 3. MOAT SCORE MODELS
# ============================================================================

class MoatFactorScore(BaseModel):
    """Single factor score in moat analysis"""
    factor: str = Field(description="Factor name (e.g., 'Pricing Power')")
    score: int = Field(description="Score 0-10", ge=0, le=10)
    weight: float = Field(description="Weight multiplier for this factor")
    weighted_score: float = Field(description="score * weight")
    rationale: str = Field(description="Explanation of score")


class MoatScoreSonucu(BaseModel):
    """Economic Moat Score (0-100)"""
    ticker: str
    total_score: int = Field(description="Total weighted score (0-100)", ge=0, le=100)
    moat_strength: str = Field(description="STRONG (80+), MEDIUM (50-79), WEAK (<50)")
    factors: List[MoatFactorScore] = Field(description="10 factor scores")
    analysis_date: str = Field(description="Date of analysis")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "total_score": 85,
                "moat_strength": "STRONG",
                "factors": [],
                "analysis_date": "2024-01-15"
            }
        }
    )


# ============================================================================
# 4. MARGIN OF SAFETY MODELS
# ============================================================================

class MarginOfSafetySonucu(BaseModel):
    """Margin of Safety calculation with buy signals"""
    ticker: str
    intrinsic_value_per_share: Decimal = Field(description="IV per share from DCF")
    current_price: Decimal = Field(description="Current market price")
    margin_of_safety_pct: float = Field(description="(IV - Price) / IV")
    upside_potential_pct: float = Field(description="(IV - Price) / Price")
    required_margin_pct: float = Field(description="Required margin based on moat score")
    buy_signal: bool = Field(description="True if margin >= required_margin")
    recommendation: str = Field(description="STRONG BUY, BUY, HOLD, AVOID")

    @field_serializer('intrinsic_value_per_share', 'current_price')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "intrinsic_value_per_share": 225.50,
                "current_price": 180.00,
                "margin_of_safety_pct": 0.202,
                "upside_potential_pct": 0.253,
                "required_margin_pct": 0.15,
                "buy_signal": True,
                "recommendation": "BUY"
            }
        }
    )


# ============================================================================
# 5. POSITION SIZING MODELS (Kelly Criterion)
# ============================================================================

class PositionSizingSonucu(BaseModel):
    """Position sizing using Modified Kelly Criterion"""
    ticker: str
    recommended_position_pct: float = Field(description="Recommended % of portfolio")
    recommended_position_usd: Optional[Decimal] = Field(
        description="Recommended $ amount (if portfolio size provided)",
        default=None
    )
    kelly_fraction: float = Field(description="Kelly fraction before 0.5 multiplier")
    win_probability: float = Field(description="Estimated win probability")
    conviction_level: str = Field(description="EXTREME (12-15%), HIGH (8-12%), STANDARD (4-8%), STARTER (0-4%)")
    max_position_pct: float = Field(description="Maximum allowed position (15%)", default=0.15)

    @field_serializer('recommended_position_usd')
    def serialize_decimal(self, value: Optional[Decimal]) -> Optional[float]:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value) if value is not None else None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "recommended_position_pct": 0.10,
                "recommended_position_usd": 10000.00,
                "kelly_fraction": 0.20,
                "win_probability": 0.75,
                "conviction_level": "HIGH",
                "max_position_pct": 0.15
            }
        }
    )


# ============================================================================
# 6. BUFFETT INDICATOR MODELS
# ============================================================================

class BuffettIndicatorSonucu(BaseModel):
    """Buffett Indicator: Total Market Cap / GDP"""
    total_market_cap_billions: Decimal = Field(description="Wilshire 5000 Total Market Index")
    us_gdp_billions: Decimal = Field(description="US GDP (annual)")
    buffett_indicator: float = Field(description="(Market Cap / GDP) * 100")
    interpretation: str = Field(
        description="Market valuation interpretation"
    )
    recommendation: str = Field(
        description="Strong Buy (<75), Buy (75-90), Fair (90-115), Caution (115-150), Danger (>150)"
    )
    analysis_date: str = Field(description="Date of analysis")

    @field_serializer('total_market_cap_billions', 'us_gdp_billions')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_market_cap_billions": 45000,
                "us_gdp_billions": 27000,
                "buffett_indicator": 166.67,
                "interpretation": "Significantly Overvalued",
                "recommendation": "Extreme Danger",
                "analysis_date": "2024-01-15"
            }
        }
    )


# ============================================================================
# 7. COMPLETE ANALYSIS MODEL (All-in-One)
# ============================================================================

class CompleteValueAnalysisSonucu(BaseModel):
    """Complete value investing analysis combining all 6 calculations"""
    ticker: str
    analysis_date: str = Field(description="ISO format datetime of analysis")

    # Core calculations
    owner_earnings: OwnerEarningsSonucu
    intrinsic_value: IntrinsicValueSonucu
    moat_score: MoatScoreSonucu
    margin_of_safety: MarginOfSafetySonucu
    position_sizing: Optional[PositionSizingSonucu] = Field(
        description="Included if portfolio_size provided",
        default=None
    )
    market_context: BuffettIndicatorSonucu

    # Final synthesis
    final_recommendation: str = Field(
        description="Overall recommendation: STRONG BUY, BUY, HOLD, AVOID"
    )
    risk_factors: List[str] = Field(
        description="Key risk factors identified",
        default_factory=list
    )
    investment_thesis: Optional[str] = Field(
        description="Summary of investment case",
        default=None
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "analysis_date": "2024-01-15T10:30:00Z",
                "owner_earnings": {},
                "intrinsic_value": {},
                "moat_score": {},
                "margin_of_safety": {},
                "position_sizing": {},
                "market_context": {},
                "final_recommendation": "BUY",
                "risk_factors": [
                    "High overall market valuation (Buffett Indicator >150)",
                    "Technology sector cyclicality"
                ],
                "investment_thesis": "Strong moat with 20% margin of safety"
            }
        }
    )


# ============================================================================
# 8. FINANCIAL STATEMENTS MODEL (Raw Data Access)
# ============================================================================

class FinancialStatementSonucu(BaseModel):
    """Raw financial statement data from Yahoo Finance"""
    ticker: str
    statement_type: str = Field(description="balance_sheet, income_statement, or cash_flow")
    period_type: str = Field(description="quarterly or annual")
    data_date: str = Field(description="Date when data was fetched")
    statements: List[Dict[str, Any]] = Field(description="List of periods with financial items")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Currency, fiscal year end, etc.")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "statement_type": "income_statement",
                "period_type": "quarterly",
                "data_date": "2024-01-15",
                "statements": [
                    {"period": "2024-Q3", "Total Revenue": 94930000000, "Net Income": 22956000000},
                    {"period": "2024-Q2", "Total Revenue": 90753000000, "Net Income": 21744000000}
                ],
                "metadata": {"currency": "USD", "fiscal_year_end": "September"}
            }
        }
    )


# ============================================================================
# 9. COMPANY INFO MODEL (Raw Data Access)
# ============================================================================

class CompanyInfoSonucu(BaseModel):
    """Company profile and fundamental information"""
    ticker: str
    company_name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    description: Optional[str] = Field(default=None, description="Company business description")
    market_cap: Optional[Decimal] = None
    enterprise_value: Optional[Decimal] = None
    employees: Optional[int] = None
    website: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    ceo: Optional[str] = Field(default=None, description="Chief Executive Officer")
    founded: Optional[int] = Field(default=None, description="Year founded")
    exchange: str = ""
    currency: str = ""
    shares_outstanding: Optional[Decimal] = None
    float_shares: Optional[Decimal] = None
    current_price: Optional[Decimal] = Field(default=None, description="Current stock price")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional info fields")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "company_name": "Apple Inc.",
                "sector": "Technology",
                "industry": "Consumer Electronics",
                "description": "Apple Inc. designs, manufactures, and markets smartphones...",
                "market_cap": 2800000000000,
                "enterprise_value": 2850000000000,
                "employees": 161000,
                "website": "https://www.apple.com",
                "address": "One Apple Park Way, Cupertino, CA 95014",
                "phone": "408-996-1010",
                "ceo": "Timothy D. Cook",
                "founded": 1976,
                "exchange": "NASDAQ",
                "currency": "USD",
                "shares_outstanding": 15550000000,
                "float_shares": 15500000000,
                "current_price": 185.92,
                "metadata": {"country": "United States", "full_time_employees": 161000}
            }
        }
    )


# ============================================================================
# 10. HISTORICAL PRICES MODEL (Raw Data Access)
# ============================================================================

class PriceDataPoint(BaseModel):
    """Single price data point (OHLCV)"""
    date: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    adj_close: Optional[Decimal] = Field(default=None, description="Adjusted for splits/dividends")


class HistoricalPricesSonucu(BaseModel):
    """Historical OHLCV price data"""
    ticker: str
    period: str = Field(description="Time period: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max")
    interval: str = Field(description="Data interval: 1d, 1wk, 1mo, etc.")
    start_date: str
    end_date: str
    data_points: List[PriceDataPoint] = Field(description="Price data for each period")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Splits, dividends info")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "period": "1y",
                "interval": "1d",
                "start_date": "2023-01-15",
                "end_date": "2024-01-15",
                "data_points": [
                    {
                        "date": "2024-01-02",
                        "open": 185.64,
                        "high": 186.95,
                        "low": 184.35,
                        "close": 185.92,
                        "volume": 82488700,
                        "adj_close": 185.92
                    }
                ],
                "metadata": {"timezone": "America/New_York", "data_points_count": 252}
            }
        }
    )


# ============================================================================
# 11. ANALYST ESTIMATES MODEL (Raw Data Access)
# ============================================================================

class AnalystEstimatesSonucu(BaseModel):
    """Analyst growth estimates and price targets"""
    ticker: str
    current_price: Optional[Decimal] = None
    target_price_mean: Optional[Decimal] = Field(default=None, description="Average analyst price target")
    target_price_low: Optional[Decimal] = None
    target_price_high: Optional[Decimal] = None
    target_price_median: Optional[Decimal] = None
    number_of_analysts: Optional[int] = None
    recommendation: Optional[str] = Field(default=None, description="Strong Buy, Buy, Hold, Sell, Strong Sell")
    recommendation_mean: Optional[float] = Field(default=None, description="1.0 = Strong Buy, 5.0 = Strong Sell")

    # Growth estimates
    revenue_growth_quarterly: Optional[float] = Field(default=None, description="Quarterly revenue growth rate")
    revenue_growth_annual: Optional[float] = Field(default=None, description="Annual revenue growth rate")
    earnings_growth_quarterly: Optional[float] = Field(default=None, description="Quarterly earnings growth rate")
    earnings_growth_annual: Optional[float] = Field(default=None, description="Annual earnings growth rate")
    earnings_growth_next_5y: Optional[float] = Field(default=None, description="5-year earnings growth estimate")

    # EPS estimates
    eps_current_year: Optional[Decimal] = Field(default=None, description="Current year EPS estimate")
    eps_next_year: Optional[Decimal] = Field(default=None, description="Next year EPS estimate")
    eps_current_quarter: Optional[Decimal] = Field(default=None, description="Current quarter EPS estimate")
    eps_next_quarter: Optional[Decimal] = Field(default=None, description="Next quarter EPS estimate")

    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional analyst data")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "current_price": 185.92,
                "target_price_mean": 210.50,
                "target_price_low": 180.00,
                "target_price_high": 250.00,
                "target_price_median": 205.00,
                "number_of_analysts": 45,
                "recommendation": "Buy",
                "recommendation_mean": 1.8,
                "revenue_growth_quarterly": 0.0234,
                "revenue_growth_annual": 0.0567,
                "earnings_growth_quarterly": 0.0345,
                "earnings_growth_annual": 0.0678,
                "earnings_growth_next_5y": 0.1234,
                "eps_current_year": 6.45,
                "eps_next_year": 7.10,
                "eps_current_quarter": 1.55,
                "eps_next_quarter": 1.68,
                "metadata": {"analyst_report_count": 45, "last_updated": "2024-01-15"}
            }
        }
    )
