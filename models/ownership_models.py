"""
Ownership & Analyst Models for Value Investing MCP

Pydantic models for:
- Ownership Analysis (Tool 13): Insider & institutional ownership
- Analyst Ratings (Tool 15): Consensus, price targets, earnings estimates
"""
from pydantic import BaseModel, Field, ConfigDict, field_serializer
from typing import Optional, List, Dict, Any
from decimal import Decimal


# ============================================================================
# OWNERSHIP ANALYSIS MODELS (Tool 13)
# ============================================================================

class InsiderTransaction(BaseModel):
    """Individual insider transaction record"""
    insider_name: str
    position: Optional[str] = Field(default=None, description="Executive position/title")
    transaction_date: str
    transaction_type: str = Field(description="Purchase, Sale, Exercise, etc.")
    shares: int = Field(description="Number of shares traded")
    price_per_share: Optional[Decimal] = Field(default=None, description="Transaction price per share")
    total_value: Optional[Decimal] = Field(default=None, description="Total transaction value")
    shares_owned_after: Optional[int] = Field(default=None, description="Shares owned after transaction")

    @field_serializer('price_per_share', 'total_value')
    def serialize_decimal(self, value: Optional[Decimal]) -> Optional[float]:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value) if value is not None else None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "insider_name": "Timothy D. Cook",
                "position": "CEO",
                "transaction_date": "2024-01-05",
                "transaction_type": "Sale",
                "shares": 500000,
                "price_per_share": 185.50,
                "total_value": 92750000,
                "shares_owned_after": 3200000
            }
        }
    )


class InsiderActivitySummary(BaseModel):
    """3-month insider activity summary and signal"""
    total_purchases_3m: int = Field(description="Number of insider purchase transactions (3 months)")
    total_sales_3m: int = Field(description="Number of insider sale transactions (3 months)")
    net_insider_activity: int = Field(description="Purchases - Sales (positive = net buying)")
    purchase_value_3m: Decimal = Field(description="Total value of insider purchases (USD)")
    sale_value_3m: Decimal = Field(description="Total value of insider sales (USD)")
    net_activity_value: Decimal = Field(description="Purchase value - Sale value (USD)")
    insider_buying_signal: str = Field(
        description="STRONG BUY, BUY, NEUTRAL, SELL, STRONG SELL based on net activity"
    )
    confidence_level: str = Field(
        description="HIGH, MEDIUM, LOW based on transaction volume and clarity"
    )

    @field_serializer('purchase_value_3m', 'sale_value_3m', 'net_activity_value')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_purchases_3m": 3,
                "total_sales_3m": 8,
                "net_insider_activity": -5,
                "purchase_value_3m": 1500000,
                "sale_value_3m": 45000000,
                "net_activity_value": -43500000,
                "insider_buying_signal": "SELL",
                "confidence_level": "HIGH"
            }
        }
    )


class InstitutionalHolder(BaseModel):
    """Top institutional holder information"""
    holder_name: str
    shares_held: int
    value_held: Decimal = Field(description="Market value of holding (USD)")
    percent_held: float = Field(description="Percentage of shares outstanding held")
    date_reported: Optional[str] = None

    @field_serializer('value_held')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "holder_name": "Vanguard Group Inc",
                "shares_held": 1300000000,
                "value_held": 241000000000,
                "percent_held": 8.36,
                "date_reported": "2024-09-30"
            }
        }
    )


class OwnershipBreakdown(BaseModel):
    """Ownership structure breakdown"""
    # Percentages
    insider_ownership_pct: float = Field(description="% owned by insiders (executives, board)")
    institutional_ownership_pct: float = Field(description="% owned by institutions")
    float_ownership_pct: float = Field(description="% of float (freely tradable shares)")

    # Absolute numbers
    shares_outstanding: int = Field(description="Total shares outstanding")
    float_shares: int = Field(description="Freely tradable shares (float)")
    shares_held_by_insiders: int = Field(description="Shares held by insiders")
    shares_held_by_institutions: int = Field(description="Shares held by institutions")

    # Top holders
    top_institutional_holders: List[InstitutionalHolder] = Field(
        description="Top 10 institutional holders"
    )
    top_mutual_fund_holders: List[InstitutionalHolder] = Field(
        description="Top 10 mutual fund holders"
    )

    # Quality assessment
    ownership_quality: str = Field(
        description="EXCELLENT (insider 5-25%, institutional 50-75%), GOOD, FAIR, POOR"
    )
    concentration_risk: str = Field(
        description="LOW (<20% in top 3), MEDIUM (20-35%), HIGH (>35%)"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "insider_ownership_pct": 0.069,
                "institutional_ownership_pct": 61.23,
                "float_ownership_pct": 99.9,
                "shares_outstanding": 15550000000,
                "float_shares": 15540000000,
                "shares_held_by_insiders": 107000000,
                "shares_held_by_institutions": 9520000000,
                "top_institutional_holders": [],
                "top_mutual_fund_holders": [],
                "ownership_quality": "GOOD",
                "concentration_risk": "MEDIUM"
            }
        }
    )


class OwnershipAnalysisSonucu(BaseModel):
    """Complete ownership analysis with insider activity and institutional holdings"""
    ticker: str
    analysis_date: str = Field(description="ISO datetime of analysis")

    # Core analysis
    ownership_breakdown: OwnershipBreakdown = Field(description="Ownership structure details")
    insider_activity_summary: InsiderActivitySummary = Field(description="3-month insider activity")
    recent_insider_transactions: List[InsiderTransaction] = Field(
        description="Up to 50 most recent insider transactions",
        default_factory=list
    )

    # Insights
    key_insights: List[str] = Field(
        description="Actionable insights from ownership analysis",
        default_factory=list
    )
    investment_signal: str = Field(
        description="BULLISH (insider buying + quality ownership), NEUTRAL, BEARISH"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "analysis_date": "2024-01-15T10:30:00Z",
                "ownership_breakdown": {},
                "insider_activity_summary": {},
                "recent_insider_transactions": [],
                "key_insights": [
                    "Strong institutional ownership at 61%, indicating confidence",
                    "Low insider ownership (0.069%) typical for mega-cap tech",
                    "Recent insider selling by executives (5 transactions)",
                    "Top 3 institutions hold 18% (moderate concentration risk)"
                ],
                "investment_signal": "NEUTRAL"
            }
        }
    )


# ============================================================================
# ANALYST RATINGS MODELS (Tool 15)
# ============================================================================

class RecommendationSummary(BaseModel):
    """Analyst recommendation consensus"""
    recommendation_key: Optional[str] = Field(default=None, description="buy, hold, sell")
    recommendation_mean: Optional[float] = Field(
        default=None,
        description="Average rating (1.0=Strong Buy, 5.0=Strong Sell)"
    )
    strong_buy_count: int = 0
    buy_count: int = 0
    hold_count: int = 0
    sell_count: int = 0
    strong_sell_count: int = 0
    total_analysts: int = Field(description="Total number of analysts covering stock")
    consensus_strength: str = Field(
        description="STRONG (>70% in one category), MODERATE (50-70%), WEAK (<50%)"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "recommendation_key": "buy",
                "recommendation_mean": 1.8,
                "strong_buy_count": 15,
                "buy_count": 20,
                "hold_count": 8,
                "sell_count": 2,
                "strong_sell_count": 0,
                "total_analysts": 45,
                "consensus_strength": "STRONG"
            }
        }
    )


class PriceTarget(BaseModel):
    """Analyst price target consensus"""
    current_price: Decimal
    target_mean: Optional[Decimal] = Field(default=None, description="Average price target")
    target_median: Optional[Decimal] = Field(default=None, description="Median price target")
    target_high: Optional[Decimal] = Field(default=None, description="Highest price target")
    target_low: Optional[Decimal] = Field(default=None, description="Lowest price target")
    upside_pct: Optional[float] = Field(
        default=None,
        description="(target_mean - current_price) / current_price * 100"
    )
    upside_median_pct: Optional[float] = Field(
        default=None,
        description="Upside based on median target"
    )
    target_range_pct: Optional[float] = Field(
        default=None,
        description="(target_high - target_low) / target_mean * 100 (uncertainty measure)"
    )
    uncertainty_level: str = Field(
        description="LOW (<20% range), MODERATE (20-40%), HIGH (>40%)"
    )

    @field_serializer('current_price', 'target_mean', 'target_median', 'target_high', 'target_low')
    def serialize_decimal(self, value: Optional[Decimal]) -> Optional[float]:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value) if value is not None else None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "current_price": 185.92,
                "target_mean": 210.50,
                "target_median": 205.00,
                "target_high": 250.00,
                "target_low": 180.00,
                "upside_pct": 13.21,
                "upside_median_pct": 10.26,
                "target_range_pct": 33.25,
                "uncertainty_level": "MODERATE"
            }
        }
    )


class EarningsEstimate(BaseModel):
    """EPS estimates by period"""
    period: str = Field(description="Current Quarter, Next Quarter, Current Year, Next Year")
    eps_estimate: Optional[Decimal] = None
    eps_high: Optional[Decimal] = None
    eps_low: Optional[Decimal] = None
    number_of_analysts: int = 0

    @field_serializer('eps_estimate', 'eps_high', 'eps_low')
    def serialize_decimal(self, value: Optional[Decimal]) -> Optional[float]:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value) if value is not None else None


class RevenueEstimate(BaseModel):
    """Revenue estimates by period"""
    period: str
    revenue_estimate: Optional[Decimal] = None
    revenue_high: Optional[Decimal] = None
    revenue_low: Optional[Decimal] = None
    number_of_analysts: int = 0
    growth_estimate: Optional[float] = Field(default=None, description="Estimated growth rate (%)")

    @field_serializer('revenue_estimate', 'revenue_high', 'revenue_low')
    def serialize_decimal(self, value: Optional[Decimal]) -> Optional[float]:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value) if value is not None else None


class GrowthEstimates(BaseModel):
    """Growth estimates across time periods"""
    current_quarter: Optional[float] = Field(default=None, description="Current quarter growth estimate (%)")
    next_quarter: Optional[float] = Field(default=None, description="Next quarter growth estimate (%)")
    current_year: Optional[float] = Field(default=None, description="Current year growth estimate (%)")
    next_year: Optional[float] = Field(default=None, description="Next year growth estimate (%)")
    next_5_years: Optional[float] = Field(default=None, description="5-year average growth estimate (%)")
    past_5_years: Optional[float] = Field(default=None, description="Historical 5-year growth (%)")
    growth_trajectory: str = Field(
        description="ACCELERATING (increasing growth), STABLE (±2%), DECELERATING"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "current_quarter": 5.2,
                "next_quarter": 6.1,
                "current_year": 8.4,
                "next_year": 10.2,
                "next_5_years": 12.5,
                "past_5_years": 15.3,
                "growth_trajectory": "DECELERATING"
            }
        }
    )


class UpgradeDowngrade(BaseModel):
    """Recent analyst upgrade/downgrade action"""
    date: str
    firm: str = Field(description="Analyst firm name")
    action: str = Field(description="Upgrade, Downgrade, Initiated, Reiterated")
    from_grade: Optional[str] = Field(default=None, description="Previous rating")
    to_grade: str = Field(description="New rating")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "date": "2024-01-10",
                "firm": "Morgan Stanley",
                "action": "Upgrade",
                "from_grade": "Equal-Weight",
                "to_grade": "Overweight"
            }
        }
    )


class AnalystRatingsSonucu(BaseModel):
    """Complete analyst ratings and earnings estimates analysis"""
    ticker: str
    analysis_date: str

    # Ratings
    recommendation_summary: RecommendationSummary
    price_targets: PriceTarget

    # Estimates
    earnings_estimates: List[EarningsEstimate] = Field(default_factory=list)
    revenue_estimates: List[RevenueEstimate] = Field(default_factory=list)
    growth_estimates: GrowthEstimates

    # Recent activity
    recent_upgrades_downgrades: List[UpgradeDowngrade] = Field(
        description="Last 3 months of analyst actions",
        default_factory=list
    )

    # Overall assessment
    analyst_sentiment: str = Field(
        description="VERY BULLISH, BULLISH, NEUTRAL, BEARISH, VERY BEARISH"
    )
    estimate_reliability: str = Field(
        description="HIGH (20+ analysts, <25% range), MODERATE, LOW"
    )
    key_insights: List[str] = Field(default_factory=list)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "analysis_date": "2024-01-15T10:30:00Z",
                "recommendation_summary": {},
                "price_targets": {},
                "earnings_estimates": [],
                "revenue_estimates": [],
                "growth_estimates": {},
                "recent_upgrades_downgrades": [],
                "analyst_sentiment": "BULLISH",
                "estimate_reliability": "HIGH",
                "key_insights": [
                    "Strong consensus with 78% buy ratings",
                    "13% upside to average price target ($210.50)",
                    "Growth expected to accelerate in next 12 months",
                    "Recent upgrade from Morgan Stanley on services momentum"
                ]
            }
        }
    )
