"""
Dividend Models for Value Investing MCP

Pydantic models for dividend analysis (Tool 14):
- Dividend history and current metrics
- Dividend growth analysis (1y, 3y, 5y)
- 5-factor dividend safety score (0-100)
- Investor suitability assessment
"""
from pydantic import BaseModel, Field, ConfigDict, field_serializer
from typing import Optional, List
from decimal import Decimal


# ============================================================================
# DIVIDEND ANALYSIS MODELS (Tool 14)
# ============================================================================

class DividendHistoryPoint(BaseModel):
    """Single dividend payment record"""
    payment_date: str = Field(description="Date dividend was paid")
    amount: Decimal = Field(description="Dividend amount per share")

    @field_serializer('amount')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "payment_date": "2023-11-16",
                "amount": 0.24
            }
        }
    )


class DividendMetrics(BaseModel):
    """Current dividend metrics"""
    dividend_rate: Optional[Decimal] = Field(default=None, description="Annual dividend rate (USD)")
    dividend_yield: Optional[float] = Field(default=None, description="Dividend yield (%)")
    trailing_annual_dividend_rate: Optional[Decimal] = Field(
        default=None,
        description="Trailing 12-month dividend rate"
    )
    payout_ratio: Optional[float] = Field(
        default=None,
        description="Dividend payout ratio (% of earnings)"
    )
    five_year_avg_yield: Optional[float] = Field(
        default=None,
        description="5-year average dividend yield (%)"
    )
    ex_dividend_date: Optional[str] = Field(default=None, description="Next ex-dividend date")
    dividend_date: Optional[str] = Field(default=None, description="Next payment date")

    @field_serializer('dividend_rate', 'trailing_annual_dividend_rate')
    def serialize_decimal(self, value: Optional[Decimal]) -> Optional[float]:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value) if value is not None else None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dividend_rate": 0.96,
                "dividend_yield": 0.52,
                "trailing_annual_dividend_rate": 0.96,
                "payout_ratio": 15.8,
                "five_year_avg_yield": 1.2,
                "ex_dividend_date": "2024-02-09",
                "dividend_date": "2024-02-16"
            }
        }
    )


class DividendGrowthAnalysis(BaseModel):
    """Dividend growth trajectory analysis"""
    dividend_growth_1y: Optional[float] = Field(
        default=None,
        description="1-year dividend growth rate (%)"
    )
    dividend_growth_3y: Optional[float] = Field(
        default=None,
        description="3-year dividend CAGR (%)"
    )
    dividend_growth_5y: Optional[float] = Field(
        default=None,
        description="5-year dividend CAGR (%)"
    )
    consecutive_increases: int = Field(
        default=0,
        description="Consecutive years with dividend increases"
    )
    consecutive_payments: int = Field(
        default=0,
        description="Consecutive years with dividend payments"
    )
    dividend_aristocrat: bool = Field(
        default=False,
        description="True if 25+ consecutive years of dividend increases"
    )
    dividend_king: bool = Field(
        default=False,
        description="True if 50+ consecutive years of dividend increases"
    )
    growth_quality: str = Field(
        description="EXCELLENT (CAGR >10%), GOOD (5-10%), MODERATE (2-5%), POOR (<2%), NONE"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dividend_growth_1y": 5.2,
                "dividend_growth_3y": 7.8,
                "dividend_growth_5y": 9.3,
                "consecutive_increases": 12,
                "consecutive_payments": 12,
                "dividend_aristocrat": False,
                "dividend_king": False,
                "growth_quality": "GOOD"
            }
        }
    )


class DividendSafetyAnalysis(BaseModel):
    """5-factor dividend safety scoring (0-100)"""
    # Overall score
    safety_score: int = Field(description="Overall safety score 0-100", ge=0, le=100)
    safety_rating: str = Field(
        description="VERY SAFE (90-100), SAFE (75-89), MODERATE RISK (60-74), AT RISK (40-59), DANGEROUS (<40)"
    )

    # Component scores (0-20 each)
    payout_ratio_score: int = Field(
        description="Score based on payout ratio (<40%=20pts, >100%=0pts)",
        ge=0,
        le=20
    )
    earnings_coverage_score: int = Field(
        description="Score based on earnings volatility (low volatility=20pts)",
        ge=0,
        le=20
    )
    cash_flow_coverage_score: int = Field(
        description="Score based on FCF/Dividends ratio (>2.0x=20pts, <1.0x=0pts)",
        ge=0,
        le=20
    )
    balance_sheet_score: int = Field(
        description="Score based on debt levels (Debt/Equity <0.3=20pts, >1.5=0pts)",
        ge=0,
        le=20
    )
    growth_sustainability_score: int = Field(
        description="Score based on dividend growth vs earnings growth (sustainable=20pts)",
        ge=0,
        le=20
    )

    # Risk factors
    risk_factors: List[str] = Field(
        description="Identified risk factors threatening dividend",
        default_factory=list
    )
    positive_factors: List[str] = Field(
        description="Positive factors supporting dividend",
        default_factory=list
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "safety_score": 82,
                "safety_rating": "SAFE",
                "payout_ratio_score": 20,
                "earnings_coverage_score": 18,
                "cash_flow_coverage_score": 20,
                "balance_sheet_score": 14,
                "growth_sustainability_score": 10,
                "risk_factors": [
                    "Payout ratio has increased from 12% to 16% over 5 years",
                    "Debt/Equity ratio of 1.97 limits financial flexibility"
                ],
                "positive_factors": [
                    "Strong FCF coverage at 2.8x annual dividends",
                    "12 consecutive years of dividend growth",
                    "Low payout ratio at 15.8% provides safety cushion"
                ]
            }
        }
    )


class DividendAnalysisSonucu(BaseModel):
    """Complete dividend analysis with safety scoring and investor suitability"""
    ticker: str
    analysis_date: str

    # Core metrics
    current_metrics: DividendMetrics = Field(description="Current dividend metrics")
    growth_analysis: DividendGrowthAnalysis = Field(description="Dividend growth trajectory")
    safety_analysis: DividendSafetyAnalysis = Field(description="5-factor safety assessment")

    # Historical data
    dividend_history: List[DividendHistoryPoint] = Field(
        description="5 years of dividend payment history",
        default_factory=list
    )

    # Overall assessment
    dividend_quality_rating: str = Field(
        description="EXCELLENT (safe + high growth), GOOD, FAIR, POOR"
    )
    investor_suitability: str = Field(
        description="INCOME INVESTOR (high yield, safe), GROWTH INVESTOR (high growth), BALANCED, NOT SUITABLE"
    )
    key_insights: List[str] = Field(
        description="Actionable insights about dividend investment",
        default_factory=list
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "analysis_date": "2024-01-15T10:30:00Z",
                "current_metrics": {},
                "growth_analysis": {},
                "safety_analysis": {},
                "dividend_history": [],
                "dividend_quality_rating": "GOOD",
                "investor_suitability": "GROWTH INVESTOR",
                "key_insights": [
                    "Low current yield (0.52%) but strong growth trajectory (9.3% CAGR)",
                    "Very safe dividend with 82/100 safety score",
                    "12 consecutive years of increases with room to grow (15.8% payout)",
                    "Best suited for dividend growth investors, not income seekers"
                ]
            }
        }
    )
