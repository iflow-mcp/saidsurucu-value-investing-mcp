"""
Moat Models

Economic moat analysis models for 10 competitive advantage factors.
Based on Morningstar's moat methodology adapted for quantitative analysis.
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, List
from enum import Enum


class MoatFactorType(str, Enum):
    """10 economic moat factors"""
    PRICING_POWER = "pricing_power"
    SWITCHING_COSTS = "switching_costs"
    NETWORK_EFFECTS = "network_effects"
    INTANGIBLE_ASSETS = "intangible_assets"
    COST_ADVANTAGES = "cost_advantages"
    EFFICIENT_SCALE = "efficient_scale"
    ROIC = "roic"
    FINANCIAL_STRENGTH = "financial_strength"
    COMPETITIVE_POSITION = "competitive_position"
    EARNINGS_QUALITY = "earnings_quality"


class MoatFactorWeights(BaseModel):
    """Weights for each moat factor in scoring"""
    pricing_power: float = Field(default=1.5, description="Gross margin trend + absolute level")
    switching_costs: float = Field(default=1.3, description="Revenue stability (low volatility)")
    network_effects: float = Field(default=1.3, description="Revenue/employee growth")
    intangible_assets: float = Field(default=1.2, description="R&D % + SG&A efficiency")
    cost_advantages: float = Field(default=1.2, description="Operating margin vs peers")
    efficient_scale: float = Field(default=1.0, description="Market cap ranking in industry")
    roic: float = Field(default=1.0, description="5-year ROIC trend")
    financial_strength: float = Field(default=1.0, description="Debt/Equity + coverage")
    competitive_position: float = Field(default=0.8, description="Market share data")
    earnings_quality: float = Field(default=0.8, description="FCF/Net Income ratio")

    def get_total_max_weighted_score(self) -> float:
        """Calculate maximum possible weighted score (all factors = 10)"""
        weights = [
            self.pricing_power, self.switching_costs, self.network_effects,
            self.intangible_assets, self.cost_advantages, self.efficient_scale,
            self.roic, self.financial_strength, self.competitive_position,
            self.earnings_quality
        ]
        return sum(w * 10 for w in weights)


class MoatFactorMetrics(BaseModel):
    """Metrics used to calculate each moat factor score"""

    # Factor 1: Pricing Power
    gross_margin_avg_5y: float = Field(description="5-year average gross margin")
    gross_margin_trend: float = Field(description="Gross margin change over 5 years")

    # Factor 2: Switching Costs
    revenue_volatility: float = Field(description="Coefficient of variation in revenue")

    # Factor 3: Network Effects
    revenue_per_employee_growth: float = Field(description="5-year growth in revenue/employee")

    # Factor 4: Intangible Assets
    rd_to_revenue: float = Field(description="R&D as % of revenue")
    sga_efficiency: float = Field(description="SG&A as % of revenue (lower is better)")

    # Factor 5: Cost Advantages
    operating_margin_vs_industry: float = Field(description="Operating margin - industry average")

    # Factor 6: Efficient Scale
    market_cap_rank: int = Field(description="Market cap ranking in industry (1 = largest)")

    # Factor 7: ROIC
    roic_avg_5y: float = Field(description="5-year average ROIC")
    roic_trend: float = Field(description="ROIC trend over 5 years")

    # Factor 8: Financial Strength
    debt_to_equity: float = Field(description="Total debt / total equity")
    interest_coverage: float = Field(description="EBIT / interest expense")

    # Factor 9: Competitive Position
    market_share: float = Field(description="Company's market share in industry")

    # Factor 10: Earnings Quality
    fcf_to_net_income: float = Field(description="Free Cash Flow / Net Income ratio")


class MoatScoringLogic(BaseModel):
    """Scoring logic for each moat factor (0-10 scale)"""

    factor_name: str = Field(description="Name of the moat factor")
    metrics_required: List[str] = Field(description="List of metric names required")
    scoring_rules: Dict[str, Any] = Field(description="Scoring thresholds and logic")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "factor_name": "Pricing Power",
                "metrics_required": ["gross_margin_avg_5y", "gross_margin_trend"],
                "scoring_rules": {
                    "margin_score": {
                        ">0.5": 6,
                        ">0.4": 4,
                        ">0.3": 2,
                        "else": 0
                    },
                    "trend_score": {
                        ">0.05": 4,
                        ">0": 2,
                        "else": 0
                    },
                    "max_score": 10
                }
            }
        }
    )


# ============================================================================
# SCORING THRESHOLDS FOR EACH FACTOR
# ============================================================================

PRICING_POWER_THRESHOLDS = {
    "excellent_margin": 0.5,  # 50%+ gross margin
    "good_margin": 0.4,       # 40-50% gross margin
    "fair_margin": 0.3,       # 30-40% gross margin
    "strong_trend": 0.05,     # 5%+ improvement
    "positive_trend": 0.0     # Any improvement
}

SWITCHING_COSTS_THRESHOLDS = {
    "very_stable": 0.05,      # <5% revenue volatility
    "stable": 0.10,           # 5-10% volatility
    "moderate": 0.15          # 10-15% volatility
}

NETWORK_EFFECTS_THRESHOLDS = {
    "strong_growth": 0.15,    # 15%+ revenue/employee growth
    "good_growth": 0.10,      # 10-15% growth
    "moderate_growth": 0.05   # 5-10% growth
}

INTANGIBLE_ASSETS_THRESHOLDS = {
    "high_rd": 0.15,          # 15%+ R&D spending
    "good_rd": 0.10,          # 10-15% R&D
    "moderate_rd": 0.05,      # 5-10% R&D
    "efficient_sga": 0.20,    # <20% SG&A
    "good_sga": 0.30          # 20-30% SG&A
}

COST_ADVANTAGES_THRESHOLDS = {
    "strong_advantage": 0.10,  # 10%+ above industry
    "good_advantage": 0.05,    # 5-10% above
    "moderate_advantage": 0.02 # 2-5% above
}

EFFICIENT_SCALE_THRESHOLDS = {
    "top_3": 3,               # Top 3 by market cap
    "top_10": 10,             # Top 10 by market cap
    "top_20": 20              # Top 20 by market cap
}

ROIC_THRESHOLDS = {
    "excellent_roic": 0.20,   # 20%+ ROIC
    "good_roic": 0.15,        # 15-20% ROIC
    "fair_roic": 0.10,        # 10-15% ROIC
    "strong_trend": 0.03,     # 3%+ improvement
    "positive_trend": 0.0     # Any improvement
}

FINANCIAL_STRENGTH_THRESHOLDS = {
    "low_debt": 0.3,          # <0.3 D/E ratio
    "moderate_debt": 0.6,     # 0.3-0.6 D/E
    "high_coverage": 10.0,    # 10x+ interest coverage
    "good_coverage": 5.0      # 5-10x coverage
}

COMPETITIVE_POSITION_THRESHOLDS = {
    "dominant": 0.30,         # 30%+ market share
    "leader": 0.20,           # 20-30% share
    "strong": 0.10            # 10-20% share
}

EARNINGS_QUALITY_THRESHOLDS = {
    "excellent_quality": 1.2,  # FCF > 120% of NI
    "good_quality": 1.0,       # FCF = NI
    "fair_quality": 0.8        # FCF = 80% of NI
}


# ============================================================================
# MOAT STRENGTH CATEGORIES
# ============================================================================

class MoatStrength(str, Enum):
    """Overall moat strength categories"""
    STRONG = "STRONG"      # 80-100 score
    MEDIUM = "MEDIUM"      # 50-79 score
    WEAK = "WEAK"          # 0-49 score


def get_moat_strength(total_score: int) -> MoatStrength:
    """Determine moat strength from total score"""
    if total_score >= 80:
        return MoatStrength.STRONG
    elif total_score >= 50:
        return MoatStrength.MEDIUM
    else:
        return MoatStrength.WEAK


# ============================================================================
# FACTOR DESCRIPTIONS
# ============================================================================

MOAT_FACTOR_DESCRIPTIONS = {
    "pricing_power": "Ability to raise prices without losing customers. Measured by gross margin level and trend.",
    "switching_costs": "Cost/difficulty for customers to switch to competitors. Measured by revenue stability.",
    "network_effects": "Value increases as more users join. Measured by revenue per employee growth.",
    "intangible_assets": "Patents, brands, regulatory licenses. Measured by R&D spending and SG&A efficiency.",
    "cost_advantages": "Structural cost advantages vs competitors. Measured by operating margin vs industry.",
    "efficient_scale": "Market dynamics limit profitable competitors. Measured by market cap ranking.",
    "roic": "Return on invested capital. Measured by 5-year average ROIC and trend.",
    "financial_strength": "Balance sheet health. Measured by debt/equity ratio and interest coverage.",
    "competitive_position": "Market share and competitive dynamics. Measured by market share percentage.",
    "earnings_quality": "Cash generation quality. Measured by free cash flow to net income ratio."
}


# ============================================================================
# SCORING EXAMPLES FOR REFERENCE
# ============================================================================

class MoatScoringExample(BaseModel):
    """Example of moat scoring for reference companies"""
    ticker: str
    company_name: str
    expected_moat_strength: MoatStrength
    key_moat_factors: List[str] = Field(description="Primary moat sources")
    estimated_score_range: str = Field(description="Expected total score range")

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ticker": "AAPL",
                    "company_name": "Apple Inc.",
                    "expected_moat_strength": "STRONG",
                    "key_moat_factors": [
                        "switching_costs",
                        "intangible_assets",
                        "pricing_power"
                    ],
                    "estimated_score_range": "80-90"
                },
                {
                    "ticker": "F",
                    "company_name": "Ford Motor Company",
                    "expected_moat_strength": "WEAK",
                    "key_moat_factors": [
                        "efficient_scale"
                    ],
                    "estimated_score_range": "30-45"
                }
            ]
        }
    )


# ============================================================================
# DEFAULT WEIGHTS INSTANCE
# ============================================================================

DEFAULT_MOAT_WEIGHTS = MoatFactorWeights()
