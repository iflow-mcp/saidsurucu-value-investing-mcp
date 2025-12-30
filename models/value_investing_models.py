"""
Core Value Investing Models

Pydantic models for 7 core value investing calculations (Tools 1-7):
1. Owner Earnings
2. Intrinsic Value (10-year DCF)
3. Moat Score
4. Margin of Safety
5. Position Sizing
6. Buffett Indicator
7. Complete Analysis

Note: Raw data models (Tools 8-11) are in raw_data_models.py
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
