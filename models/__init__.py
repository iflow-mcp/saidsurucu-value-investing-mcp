"""
Value Investing MCP Models
"""
# Core value investing models (Tools 1-7)
from models.value_investing_models import (
    OwnerEarningsComponents,
    OwnerEarningsSonucu,
    DCFProjection,
    IntrinsicValueSonucu,
    MoatFactorScore,
    MoatScoreSonucu,
    MarginOfSafetySonucu,
    PositionSizingSonucu,
    BuffettIndicatorSonucu,
    CompleteValueAnalysisSonucu,
)

# Moat analysis models
from models.moat_models import (
    MoatFactorType,
    MoatFactorWeights,
    MoatFactorMetrics,
    MoatStrength,
    DEFAULT_MOAT_WEIGHTS,
)

# Raw data access models (Tools 8-11)
from models.raw_data_models import (
    FinancialStatementSonucu,
    CompanyInfoSonucu,
    PriceDataPoint,
    HistoricalPricesSonucu,
    AnalystEstimatesSonucu,
)

# Stock screening models (Tool 12)
from models.screening_models import (
    ScreenerPreset,
    StockScreenerFilters,
    ScreenedStockMetrics,
    StockScreenerSonucu,
)

# Ownership analysis models (Tool 13)
from models.ownership_models import (
    InsiderTransaction,
    InsiderActivitySummary,
    InstitutionalHolder,
    OwnershipBreakdown,
    OwnershipAnalysisSonucu,
    # Analyst ratings models (Tool 15)
    RecommendationSummary,
    PriceTarget,
    EarningsEstimate,
    RevenueEstimate,
    GrowthEstimates,
    UpgradeDowngrade,
    AnalystRatingsSonucu,
)

# Dividend analysis models (Tool 14)
from models.dividend_models import (
    DividendHistoryPoint,
    DividendMetrics,
    DividendGrowthAnalysis,
    DividendSafetyAnalysis,
    DividendAnalysisSonucu,
)

# Risk metrics models (Tool 16)
from models.risk_models import (
    GovernanceRisk,
    ShortInterestMetrics,
    VolatilityRisk,
    FinancialHealthRisk,
    RiskMetricsSonucu,
)

__all__ = [
    # Core value investing models (Tools 1-7)
    'OwnerEarningsComponents',
    'OwnerEarningsSonucu',
    'DCFProjection',
    'IntrinsicValueSonucu',
    'MoatFactorScore',
    'MoatScoreSonucu',
    'MarginOfSafetySonucu',
    'PositionSizingSonucu',
    'BuffettIndicatorSonucu',
    'CompleteValueAnalysisSonucu',

    # Moat models
    'MoatFactorType',
    'MoatFactorWeights',
    'MoatFactorMetrics',
    'MoatStrength',
    'DEFAULT_MOAT_WEIGHTS',

    # Raw data access models (Tools 8-11)
    'FinancialStatementSonucu',
    'CompanyInfoSonucu',
    'PriceDataPoint',
    'HistoricalPricesSonucu',
    'AnalystEstimatesSonucu',

    # Stock screening models (Tool 12)
    'ScreenerPreset',
    'StockScreenerFilters',
    'ScreenedStockMetrics',
    'StockScreenerSonucu',

    # Ownership analysis models (Tool 13)
    'InsiderTransaction',
    'InsiderActivitySummary',
    'InstitutionalHolder',
    'OwnershipBreakdown',
    'OwnershipAnalysisSonucu',

    # Dividend analysis models (Tool 14)
    'DividendHistoryPoint',
    'DividendMetrics',
    'DividendGrowthAnalysis',
    'DividendSafetyAnalysis',
    'DividendAnalysisSonucu',

    # Analyst ratings models (Tool 15)
    'RecommendationSummary',
    'PriceTarget',
    'EarningsEstimate',
    'RevenueEstimate',
    'GrowthEstimates',
    'UpgradeDowngrade',
    'AnalystRatingsSonucu',

    # Risk metrics models (Tool 16)
    'GovernanceRisk',
    'ShortInterestMetrics',
    'VolatilityRisk',
    'FinancialHealthRisk',
    'RiskMetricsSonucu',
]
