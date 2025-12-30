"""
Raw Data Models for Value Investing MCP

Pydantic models for raw data access tools (Tools 8-11):
- Financial Statements
- Company Info
- Historical Prices
- Analyst Estimates
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from decimal import Decimal


# ============================================================================
# FINANCIAL STATEMENTS MODEL (Tool 8)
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
# COMPANY INFO MODEL (Tool 9)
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
# HISTORICAL PRICES MODEL (Tool 10)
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
# ANALYST ESTIMATES MODEL (Tool 11)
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
