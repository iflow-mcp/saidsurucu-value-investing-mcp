"""
Screening Models for Value Investing MCP

Pydantic models for stock screening (Tool 12):
- Stock Screener with yfscreen integration
- Preset filters for value investing strategies
"""
from pydantic import BaseModel, Field, ConfigDict, field_serializer
from typing import Optional, List, Dict, Any
from decimal import Decimal
from enum import Enum


# ============================================================================
# SCREENING PRESETS
# ============================================================================

class ScreenerPreset(str, Enum):
    """Predefined screening strategies following value investing principles"""
    VALUE_STOCKS = "value_stocks"
    BUFFETT_STYLE = "buffett_style"
    DIVIDEND_ARISTOCRATS = "dividend_aristocrats"
    QUALITY_MOAT = "quality_moat"
    DEEP_VALUE = "deep_value"
    DIVIDEND_GROWTH = "dividend_growth"
    GROWTH_STOCKS = "growth_stocks"


# ============================================================================
# STOCK SCREENER MODELS (Tool 12)
# ============================================================================

class StockScreenerFilters(BaseModel):
    """Filter parameters for stock screening

    Based on 96 equity filters from yfscreen, organized by category
    """
    # Valuation filters
    pe_ratio_max: Optional[float] = Field(default=None, description="Maximum P/E ratio")
    pe_ratio_min: Optional[float] = Field(default=None, description="Minimum P/E ratio")
    pb_ratio_max: Optional[float] = Field(default=None, description="Maximum P/B ratio")
    pb_ratio_min: Optional[float] = Field(default=None, description="Minimum P/B ratio")
    peg_ratio_max: Optional[float] = Field(default=None, description="Maximum PEG ratio")

    # Profitability filters
    roe_min: Optional[float] = Field(default=None, description="Minimum Return on Equity (%)")
    roa_min: Optional[float] = Field(default=None, description="Minimum Return on Assets (%)")
    profit_margin_min: Optional[float] = Field(default=None, description="Minimum profit margin (%)")
    operating_margin_min: Optional[float] = Field(default=None, description="Minimum operating margin (%)")

    # Growth filters
    revenue_growth_min: Optional[float] = Field(default=None, description="Minimum revenue growth (%)")
    earnings_growth_min: Optional[float] = Field(default=None, description="Minimum earnings growth (%)")

    # Financial Health filters
    debt_to_equity_max: Optional[float] = Field(default=None, description="Maximum Debt/Equity ratio")
    current_ratio_min: Optional[float] = Field(default=None, description="Minimum current ratio")
    quick_ratio_min: Optional[float] = Field(default=None, description="Minimum quick ratio")

    # Dividend filters
    dividend_yield_min: Optional[float] = Field(default=None, description="Minimum dividend yield (%)")
    payout_ratio_max: Optional[float] = Field(default=None, description="Maximum payout ratio (%)")

    # Market cap filters
    market_cap_min: Optional[Decimal] = Field(default=None, description="Minimum market cap (USD)")
    market_cap_max: Optional[Decimal] = Field(default=None, description="Maximum market cap (USD)")

    # Volume and liquidity
    volume_min: Optional[int] = Field(default=None, description="Minimum average volume")
    price_min: Optional[Decimal] = Field(default=None, description="Minimum price per share")
    price_max: Optional[Decimal] = Field(default=None, description="Maximum price per share")

    # Risk filters
    beta_max: Optional[float] = Field(default=None, description="Maximum beta")
    beta_min: Optional[float] = Field(default=None, description="Minimum beta")

    # Sector/Industry filters
    sector: Optional[str] = Field(default=None, description="Sector filter (e.g., 'Technology', 'Healthcare')")
    industry: Optional[str] = Field(default=None, description="Industry filter")

    # Custom filters (advanced yfscreen filters)
    custom_filters: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional yfscreen-specific filters"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "pe_ratio_max": 20.0,
                "roe_min": 15.0,
                "debt_to_equity_max": 0.5,
                "operating_margin_min": 15.0,
                "market_cap_min": 10000000000,
                "dividend_yield_min": 2.0
            }
        }
    )


class ScreenedStockMetrics(BaseModel):
    """Metrics for a single stock from screening results"""
    ticker: str
    company_name: str
    sector: Optional[str] = None
    industry: Optional[str] = None

    # Price and valuation
    current_price: Decimal
    market_cap: Decimal
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    peg_ratio: Optional[float] = None

    # Profitability
    roe: Optional[float] = Field(default=None, description="Return on Equity (%)")
    roa: Optional[float] = Field(default=None, description="Return on Assets (%)")
    profit_margin: Optional[float] = Field(default=None, description="Profit margin (%)")
    operating_margin: Optional[float] = Field(default=None, description="Operating margin (%)")

    # Growth
    revenue_growth: Optional[float] = Field(default=None, description="Revenue growth (%)")
    earnings_growth: Optional[float] = Field(default=None, description="Earnings growth (%)")

    # Financial Health
    debt_to_equity: Optional[float] = None
    current_ratio: Optional[float] = None
    quick_ratio: Optional[float] = None

    # Dividend
    dividend_yield: Optional[float] = Field(default=None, description="Dividend yield (%)")
    payout_ratio: Optional[float] = Field(default=None, description="Payout ratio (%)")

    # Risk
    beta: Optional[float] = None

    # Screening score
    screening_score: Optional[int] = Field(
        default=None,
        description="Composite score 0-100 based on filter match quality",
        ge=0,
        le=100
    )

    @field_serializer('current_price', 'market_cap')
    def serialize_decimal(self, value: Decimal) -> float:
        """Serialize Decimal fields as float for JSON compatibility"""
        return float(value)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ticker": "AAPL",
                "company_name": "Apple Inc.",
                "sector": "Technology",
                "industry": "Consumer Electronics",
                "current_price": 185.92,
                "market_cap": 2800000000000,
                "pe_ratio": 28.5,
                "pb_ratio": 42.3,
                "peg_ratio": 2.4,
                "roe": 147.5,
                "roa": 22.4,
                "profit_margin": 25.3,
                "operating_margin": 30.1,
                "revenue_growth": 5.6,
                "earnings_growth": 7.8,
                "debt_to_equity": 1.97,
                "current_ratio": 0.98,
                "quick_ratio": 0.82,
                "dividend_yield": 0.52,
                "payout_ratio": 15.8,
                "beta": 1.29,
                "screening_score": 78
            }
        }
    )


class StockScreenerSonucu(BaseModel):
    """Stock screening results with applied filters"""
    preset_used: Optional[str] = Field(default=None, description="Preset strategy name if used")
    filters_applied: Dict[str, Any] = Field(description="Actual filters applied to screening")
    total_matches: int = Field(description="Total number of stocks matching criteria")
    results_returned: int = Field(description="Number of results in this response")
    region: str = Field(default="US", description="Market region (US, TR, etc.)")
    screening_date: str = Field(description="ISO datetime when screening was performed")

    # Screened stocks
    stocks: List[ScreenedStockMetrics] = Field(description="List of stocks matching criteria")

    # Metadata
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Universe size, filters available, etc."
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "preset_used": "buffett_style",
                "filters_applied": {
                    "pe_ratio_max": 20.0,
                    "roe_min": 15.0,
                    "debt_to_equity_max": 0.5,
                    "operating_margin_min": 15.0,
                    "market_cap_min": 10000000000
                },
                "total_matches": 42,
                "results_returned": 25,
                "region": "US",
                "screening_date": "2024-01-15T10:30:00Z",
                "stocks": [],
                "metadata": {
                    "universe_size": 5000,
                    "filters_available": 96,
                    "execution_time_ms": 1250
                }
            }
        }
    )
