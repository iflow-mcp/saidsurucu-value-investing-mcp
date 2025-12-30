"""
Risk Metrics Models for Value Investing MCP

Pydantic models for risk analysis (Tool 16):
- Governance Risk (audit, board, compensation)
- Short Interest Metrics (squeeze potential)
- Volatility Risk (beta, 52-week range)
- Financial Health Risk (Altman Z-Score, leverage, liquidity)
- Overall Risk Score (0-100, lower is better)
"""
from pydantic import BaseModel, Field, ConfigDict, field_serializer
from typing import Optional, List
from decimal import Decimal


# ============================================================================
# RISK METRICS MODELS (Tool 16)
# ============================================================================

class GovernanceRisk(BaseModel):
    """Corporate governance risk assessment (1-10 scale, 1=best)"""
    audit_risk: Optional[int] = Field(default=None, description="Audit risk score (1-10)", ge=1, le=10)
    board_risk: Optional[int] = Field(default=None, description="Board risk score (1-10)", ge=1, le=10)
    compensation_risk: Optional[int] = Field(
        default=None,
        description="Compensation risk score (1-10)",
        ge=1,
        le=10
    )
    shareholder_rights_risk: Optional[int] = Field(
        default=None,
        description="Shareholder rights risk score (1-10)",
        ge=1,
        le=10
    )
    overall_governance_risk: Optional[int] = Field(
        default=None,
        description="Overall governance risk (1-10)",
        ge=1,
        le=10
    )
    governance_quality: str = Field(
        description="EXCELLENT (avg<3), GOOD (3-5), FAIR (5-7), POOR (>7)"
    )
    key_concerns: List[str] = Field(
        description="Specific governance concerns (where score >7)",
        default_factory=list
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "audit_risk": 7,
                "board_risk": 1,
                "compensation_risk": 3,
                "shareholder_rights_risk": 1,
                "overall_governance_risk": 1,
                "governance_quality": "GOOD",
                "key_concerns": ["Audit risk elevated at 7/10"]
            }
        }
    )


class ShortInterestMetrics(BaseModel):
    """Short interest and squeeze potential"""
    shares_short: Optional[int] = Field(default=None, description="Total shares sold short")
    short_ratio: Optional[float] = Field(
        default=None,
        description="Days to cover (shares short / avg daily volume)"
    )
    short_percent_of_float: Optional[float] = Field(
        default=None,
        description="% of float shares sold short"
    )
    short_percent_of_shares_outstanding: Optional[float] = Field(
        default=None,
        description="% of total shares sold short"
    )
    short_interest_level: str = Field(
        description="LOW (<5%), MODERATE (5-10%), HIGH (10-20%), EXTREME (>20%)"
    )
    short_squeeze_potential: str = Field(
        description="HIGH (ratio>7 AND pct>15%), MODERATE (ratio>5 OR pct>10%), LOW"
    )
    short_sentiment: str = Field(
        description="BULLISH (<3% short), NEUTRAL (3-8%), BEARISH (>8%)"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "shares_short": 122000000,
                "short_ratio": 2.83,
                "short_percent_of_float": 0.83,
                "short_percent_of_shares_outstanding": 0.79,
                "short_interest_level": "LOW",
                "short_squeeze_potential": "LOW",
                "short_sentiment": "BULLISH"
            }
        }
    )


class VolatilityRisk(BaseModel):
    """Price volatility and beta analysis"""
    beta: Optional[float] = Field(default=None, description="Beta vs market (SPY)")
    beta_3y: Optional[float] = Field(default=None, description="3-year beta")
    fifty_two_week_high: Optional[Decimal] = Field(default=None, description="52-week high price")
    fifty_two_week_low: Optional[Decimal] = Field(default=None, description="52-week low price")
    current_price: Optional[Decimal] = Field(default=None, description="Current stock price")
    price_vs_high_pct: Optional[float] = Field(
        default=None,
        description="% from 52-week high (negative if below)"
    )
    price_vs_low_pct: Optional[float] = Field(
        default=None,
        description="% from 52-week low (positive)"
    )
    volatility_rating: str = Field(
        description="LOW (beta<0.8), MODERATE (0.8-1.2), HIGH (>1.2)"
    )
    price_position: str = Field(
        description="NEAR HIGH (within 10% of high), MIDDLE, NEAR LOW (within 10% of low)"
    )

    @field_serializer('fifty_two_week_high', 'fifty_two_week_low', 'current_price')
    def serialize_decimal(self, value: Optional[Decimal]) -> Optional[float]:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value) if value is not None else None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "beta": 1.29,
                "beta_3y": 1.25,
                "fifty_two_week_high": 199.62,
                "fifty_two_week_low": 164.08,
                "current_price": 185.92,
                "price_vs_high_pct": -6.86,
                "price_vs_low_pct": 13.31,
                "volatility_rating": "MODERATE",
                "price_position": "MIDDLE"
            }
        }
    )


class FinancialHealthRisk(BaseModel):
    """Financial health and solvency risk"""
    # Leverage metrics
    debt_to_equity: Optional[float] = Field(default=None, description="Debt/Equity ratio")
    debt_to_assets: Optional[float] = Field(default=None, description="Debt/Assets ratio")

    # Liquidity metrics
    current_ratio: Optional[float] = Field(default=None, description="Current ratio")
    quick_ratio: Optional[float] = Field(default=None, description="Quick ratio (acid test)")

    # Solvency metrics
    altman_z_score: Optional[float] = Field(
        default=None,
        description="Altman Z-Score (>2.99=safe, 1.81-2.99=grey, <1.81=distress)"
    )
    interest_coverage: Optional[float] = Field(
        default=None,
        description="EBIT / Interest Expense (times interest earned)"
    )

    # Risk classifications
    leverage_risk: str = Field(
        description="LOW (D/E<0.5), MODERATE (0.5-1.0), HIGH (>1.0)"
    )
    liquidity_risk: str = Field(
        description="LOW (CR>2.0 AND QR>1.5), MODERATE, HIGH (CR<1.5 OR QR<1.0)"
    )
    solvency_risk: str = Field(
        description="LOW (Z>2.99), MODERATE (1.81-2.99), HIGH (<1.81), CRITICAL (<1.0)"
    )
    overall_financial_health: str = Field(
        description="EXCELLENT (all LOW), GOOD, FAIR, POOR (any HIGH), CRITICAL (Z<1.0)"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "debt_to_equity": 1.97,
                "debt_to_assets": 0.32,
                "current_ratio": 0.98,
                "quick_ratio": 0.82,
                "altman_z_score": 4.52,
                "interest_coverage": 45.3,
                "leverage_risk": "HIGH",
                "liquidity_risk": "MODERATE",
                "solvency_risk": "LOW",
                "overall_financial_health": "GOOD"
            }
        }
    )


class RiskMetricsSonucu(BaseModel):
    """Complete multi-dimensional risk assessment"""
    ticker: str
    analysis_date: str

    # Risk components
    governance_risk: GovernanceRisk = Field(description="Corporate governance risk")
    short_interest: ShortInterestMetrics = Field(description="Short interest analysis")
    volatility: VolatilityRisk = Field(description="Price volatility metrics")
    financial_health: FinancialHealthRisk = Field(description="Financial health and solvency")

    # Overall risk score (0-100, lower is better)
    overall_risk_score: int = Field(
        description="Composite risk score 0-100 (lower is better)",
        ge=0,
        le=100
    )
    overall_risk_rating: str = Field(
        description="LOW RISK (0-30), MODERATE RISK (31-50), HIGH RISK (51-70), VERY HIGH RISK (71-100)"
    )

    # Risk breakdown
    critical_risks: List[str] = Field(
        description="Most important risk factors requiring attention",
        default_factory=list
    )
    mitigating_factors: List[str] = Field(
        description="Positive factors that offset risks",
        default_factory=list
    )

    # Investor suitability
    suitable_for: str = Field(
        description="CONSERVATIVE (risk<30), MODERATE (30-50), AGGRESSIVE (>50)"
    )

    # Insights
    key_insights: List[str] = Field(
        description="Actionable risk insights",
        default_factory=list
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "analysis_date": "2024-01-15T10:30:00Z",
                "governance_risk": {},
                "short_interest": {},
                "volatility": {},
                "financial_health": {},
                "overall_risk_score": 38,
                "overall_risk_rating": "MODERATE RISK",
                "critical_risks": [
                    "High leverage with Debt/Equity ratio of 1.97",
                    "Current ratio below 1.0 indicates liquidity concerns",
                    "Audit risk score elevated at 7/10"
                ],
                "mitigating_factors": [
                    "Excellent Altman Z-Score of 4.52 (well above safe zone)",
                    "Strong interest coverage at 45x earnings",
                    "Low short interest suggests market confidence",
                    "Good governance overall despite audit concerns"
                ],
                "suitable_for": "MODERATE",
                "key_insights": [
                    "Overall moderate risk profile suitable for balanced investors",
                    "Financial leverage is high but manageable given strong earnings",
                    "Watch liquidity metrics if economic conditions worsen",
                    "Governance generally strong with isolated audit concern"
                ]
            }
        }
    )
