"""
Value Investing Provider

Core provider implementing 10 value investing calculations:
1. Owner Earnings
2. Intrinsic Value (10-year DCF)
3. Margin of Safety
4. Position Sizing (Kelly Criterion)
5. Buffett Indicator
6. Ownership Analysis
7. Dividend Analysis
8. Analyst Ratings
9. Risk Metrics

This is the main entry point that composes all mixin classes.
For implementation details, see:
- vi_base.py: Helper methods and utilities
- vi_core.py: Core valuations (Owner Earnings, Intrinsic Value, MoS, Position Sizing)
- vi_ownership.py: Ownership analysis
- vi_dividend.py: Dividend analysis
- vi_analyst.py: Buffett Indicator, Analyst Ratings
- vi_risk.py: Risk Metrics
"""
import logging

from providers.yfinance_provider import YahooFinanceProvider
from providers.worldbank_provider import WorldBankProvider
from .vi_base import ValueInvestingBaseMixin
from .vi_core import CoreValuationsMixin
from .vi_ownership import OwnershipMixin
from .vi_dividend import DividendMixin
from .vi_analyst import AnalystMixin
from .vi_risk import RiskMixin

# Re-export all models for backward compatibility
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


class ValueInvestingProvider(
    ValueInvestingBaseMixin,
    CoreValuationsMixin,
    OwnershipMixin,
    DividendMixin,
    AnalystMixin,
    RiskMixin,
):
    """
    Provider for Warren Buffett value investing calculations.

    Combines all mixin classes to provide a complete interface:
    - ValueInvestingBaseMixin: Helper methods and utilities
    - CoreValuationsMixin: Owner Earnings, Intrinsic Value, MoS, Position Sizing
    - OwnershipMixin: Ownership analysis
    - DividendMixin: Dividend analysis
    - AnalystMixin: Buffett Indicator, Analyst Ratings
    - RiskMixin: Risk Metrics

    Example:
        yf = YahooFinanceProvider()
        wb = WorldBankProvider()
        provider = ValueInvestingProvider(yf, wb)

        # Core valuations
        oe = await provider.calculate_owner_earnings("AAPL")
        iv = await provider.calculate_intrinsic_value("AAPL")
        mos = await provider.calculate_margin_of_safety("AAPL")

        # Market analysis
        buffett = await provider.calculate_buffett_indicator()

        # Ownership and dividends
        ownership = await provider.analyze_ownership("AAPL")
        dividends = await provider.analyze_dividends("AAPL")

        # Analyst and risk
        analyst = await provider.analyze_analyst_ratings("AAPL")
        risk = await provider.analyze_risk_metrics("AAPL")
    """

    def __init__(self, yf_provider: YahooFinanceProvider, wb_provider: WorldBankProvider):
        """
        Initialize the Value Investing Provider.

        Args:
            yf_provider: Yahoo Finance data provider
            wb_provider: World Bank data provider
        """
        self.yf = yf_provider
        self.wb = wb_provider
        self.moat_scorer = None  # Will be set after MoatScorerProvider initialization


# Re-export for backward compatibility
__all__ = [
    'ValueInvestingProvider',
    # Value investing models
    'OwnerEarningsComponents',
    'OwnerEarningsSonucu',
    'DCFProjection',
    'IntrinsicValueSonucu',
    'MarginOfSafetySonucu',
    'PositionSizingSonucu',
    'BuffettIndicatorSonucu',
    # Ownership models
    'InsiderTransaction',
    'InsiderActivitySummary',
    'InstitutionalHolder',
    'OwnershipBreakdown',
    'OwnershipAnalysisSonucu',
    'AnalystRatingsSonucu',
    'RecommendationSummary',
    'PriceTarget',
    'EarningsEstimate',
    'RevenueEstimate',
    'GrowthEstimates',
    'UpgradeDowngrade',
    # Dividend models
    'DividendHistoryPoint',
    'DividendMetrics',
    'DividendGrowthAnalysis',
    'DividendSafetyAnalysis',
    'DividendAnalysisSonucu',
    # Risk models
    'GovernanceRisk',
    'ShortInterestMetrics',
    'VolatilityRisk',
    'FinancialHealthRisk',
    'RiskMetricsSonucu',
]
