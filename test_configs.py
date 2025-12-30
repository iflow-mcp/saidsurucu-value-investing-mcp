"""
Test configurations for MCP client test suite.

This module contains test case definitions, ticker configurations,
and validation rules for all 12 tools in the value-investing-mcp server.
"""

# ===== TICKER CONFIGURATIONS =====

PRIMARY_TICKERS = {
    "AAPL": {
        "name": "Apple Inc.",
        "expected_moat": "STRONG",
        "sector": "Technology",
        "typical_price_range": (150, 200),
    },
    "MSFT": {
        "name": "Microsoft Corporation",
        "expected_moat": "STRONG",
        "sector": "Technology",
        "typical_price_range": (300, 450),
    }
}

# ===== TOOL 0: search_ticker =====

TOOL_0_TESTS = [
    {
        "company_name": "Apple",
        "expected_ticker": "AAPL",
        "expected_name": "Apple Inc.",
    },
    {
        "company_name": "Microsoft",
        "expected_ticker": "MSFT",
        "expected_name": "Microsoft Corporation",
    },
]

# ===== TOOL 1: calculate_owner_earnings =====

TOOL_1_TESTS = [
    {
        "ticker": "AAPL",
        "period": "TTM",
        "expected_quality_scores": ["EXCELLENT", "GOOD", "FAIR", "POOR"],
    },
    {
        "ticker": "MSFT",
        "period": "TTM",
        "expected_quality_scores": ["EXCELLENT", "GOOD", "FAIR", "POOR"],
    },
]

# ===== TOOL 2: calculate_intrinsic_value =====

TOOL_2_TESTS = [
    {
        "ticker": "AAPL",
        "owner_earnings": None,  # Auto-calculate
        "discount_rate": None,   # Use default (10Y Treasury + 5%)
        "expected_projections_count": 10,
    },
    {
        "ticker": "MSFT",
        "owner_earnings": None,
        "discount_rate": 0.10,   # Custom 10% discount
        "expected_projections_count": 10,
    },
]

# ===== TOOL 3: calculate_moat_score =====

TOOL_3_TESTS = [
    {
        "ticker": "AAPL",
        "expected_strength_options": ["STRONG", "MEDIUM", "WEAK"],
        "expected_min_score": 0,
        "expected_max_score": 100,
    },
    {
        "ticker": "MSFT",
        "expected_strength_options": ["STRONG", "MEDIUM", "WEAK"],
        "expected_min_score": 0,
        "expected_max_score": 100,
    },
]

# ===== TOOL 4: calculate_margin_of_safety =====

TOOL_4_TESTS = [
    {
        "ticker": "AAPL",
        "intrinsic_value": None,  # Auto-calculate
        "moat_score": None,       # Auto-calculate
        "expected_recommendations": ["STRONG BUY", "BUY", "HOLD", "AVOID"],
    },
]

# ===== TOOL 5: calculate_position_size =====

TOOL_5_TESTS = [
    {
        "ticker": "AAPL",
        "portfolio_size": 100000.0,
        "margin_of_safety": None,
        "moat_score": None,
        "expected_max_position_pct": 0.15,  # Max 15%
    },
    {
        "ticker": "MSFT",
        "portfolio_size": 250000.0,
        "margin_of_safety": None,
        "moat_score": None,
        "expected_max_position_pct": 0.15,  # Max 15%
    },
]

# ===== TOOL 6: calculate_buffett_indicator =====

TOOL_6_TESTS = [
    {
        # No parameters needed
        "expected_indicator_min": 0,  # Should be positive
    },
]

# ===== TOOL 7: analyze_stock_complete =====

TOOL_7_TESTS = [
    {
        "ticker": "AAPL",
        "portfolio_size": 100000.0,
        "expected_recommendations": ["STRONG BUY", "BUY", "HOLD", "AVOID"],
    },
    {
        "ticker": "MSFT",
        "portfolio_size": None,  # Test without position sizing
        "expected_recommendations": ["STRONG BUY", "BUY", "HOLD", "AVOID"],
    },
]

# ===== TOOL 8: get_financial_statements =====

TOOL_8_TESTS = [
    {
        "ticker": "AAPL",
        "statement_type": "income_statement",
        "period_type": "quarterly",
        "expected_min_periods": 1,
    },
    {
        "ticker": "AAPL",
        "statement_type": "balance_sheet",
        "period_type": "annual",
        "expected_min_periods": 1,
    },
    {
        "ticker": "MSFT",
        "statement_type": "cash_flow",
        "period_type": "quarterly",
        "expected_min_periods": 1,
    },
]

# ===== TOOL 9: get_company_info =====

TOOL_9_TESTS = [
    {
        "ticker": "AAPL",
        "expected_fields": ["company_name", "sector", "industry"],
    },
    {
        "ticker": "MSFT",
        "expected_fields": ["company_name", "sector", "industry"],
    },
]

# ===== TOOL 10: get_historical_prices =====

TOOL_10_TESTS = [
    {
        "ticker": "AAPL",
        "period": "1mo",
        "interval": "1d",
        "expected_min_data_points": 1,
    },
    {
        "ticker": "MSFT",
        "period": "1y",
        "interval": "1wk",
        "expected_min_data_points": 1,
    },
]

# ===== TOOL 11: get_analyst_estimates =====

TOOL_11_TESTS = [
    {
        "ticker": "AAPL",
        "expected_fields": ["target_price_mean", "number_of_analysts"],
    },
    {
        "ticker": "MSFT",
        "expected_fields": ["target_price_mean", "number_of_analysts"],
    },
]

# ===== TOOL 12: stock_screener =====

TOOL_12_TESTS = [
    {
        "preset": "buffett_style",
        "limit": 5,
        "region": "US",
        "expected_min_stocks": 1,
    },
    {
        "preset": "value_stocks",
        "limit": 3,
        "region": "US",
        "expected_min_stocks": 1,
    },
]

# ===== TOOL 13: get_ownership_analysis =====

TOOL_13_TESTS = [
    {
        "ticker": "AAPL",
        "market": "US",
        "expected_fields": ["ownership_breakdown", "investment_signal"],
    },
    {
        "ticker": "MSFT",
        "market": "US",
        "expected_fields": ["ownership_breakdown", "investment_signal"],
    },
]

# ===== TOOL 14: get_dividend_analysis =====

TOOL_14_TESTS = [
    {
        "ticker": "JNJ",  # Known dividend aristocrat
        "market": "US",
        "expected_fields": ["current_metrics", "investor_suitability"],
    },
    {
        "ticker": "AAPL",
        "market": "US",
        "expected_fields": ["current_metrics", "investor_suitability"],
    },
]

# ===== TOOL 15: get_analyst_ratings =====

TOOL_15_TESTS = [
    {
        "ticker": "AAPL",
        "market": "US",
        "expected_fields": ["recommendation_summary", "price_targets", "analyst_sentiment"],
    },
    {
        "ticker": "MSFT",
        "market": "US",
        "expected_fields": ["recommendation_summary", "price_targets", "analyst_sentiment"],
    },
]

# ===== TOOL 16: get_risk_metrics =====

TOOL_16_TESTS = [
    {
        "ticker": "AAPL",
        "market": "US",
        "expected_fields": ["overall_risk_score", "overall_risk_rating", "suitable_for"],
    },
    {
        "ticker": "TSLA",  # Higher risk stock
        "market": "US",
        "expected_fields": ["overall_risk_score", "overall_risk_rating", "suitable_for"],
    },
]

# ===== VALIDATION RULES =====

VALIDATION_RULES = {
    "owner_earnings": {
        "required_fields": ["owner_earnings_usd", "quality_score", "oe_to_net_income_ratio"],
        "quality_scores": ["EXCELLENT", "GOOD", "FAIR", "POOR"],
        "min_oe_ratio": 0,
    },
    "intrinsic_value": {
        "required_fields": ["intrinsic_value_per_share", "projections", "growth_rate_y1_5"],
        "projections_count": 10,
        "min_growth_rate": 0,
        "max_growth_rate": 0.15,
    },
    "moat_score": {
        "required_fields": ["total_score", "moat_strength"],
        "min_score": 0,
        "max_score": 100,
        "strength_options": ["STRONG", "MEDIUM", "WEAK"],
    },
    "margin_of_safety": {
        "required_fields": ["margin_of_safety_pct", "recommendation"],
        "recommendations": ["STRONG BUY", "BUY", "HOLD", "AVOID"],
    },
    "position_size": {
        "required_fields": ["recommended_position_pct"],
        "min_position": 0,
        "max_position": 0.15,  # Max 15%
    },
    "buffett_indicator": {
        "required_fields": ["buffett_indicator", "interpretation"],
        "min_indicator": 0,
    },
}

# ===== TOOL METADATA =====

TOOL_METADATA = {
    0: {
        "name": "search_ticker",
        "description": "Search for stock ticker symbols",
        "category": "data",
    },
    1: {
        "name": "calculate_owner_earnings",
        "description": "Calculate owner earnings (Buffett's economic earnings)",
        "category": "calculation",
    },
    2: {
        "name": "calculate_intrinsic_value",
        "description": "Calculate 10-year DCF intrinsic value",
        "category": "calculation",
    },
    3: {
        "name": "calculate_moat_score",
        "description": "Calculate economic moat score (0-100)",
        "category": "calculation",
    },
    4: {
        "name": "calculate_margin_of_safety",
        "description": "Calculate margin of safety and recommendation",
        "category": "calculation",
    },
    5: {
        "name": "calculate_position_size",
        "description": "Calculate position size (Modified Kelly Criterion)",
        "category": "calculation",
    },
    6: {
        "name": "calculate_buffett_indicator",
        "description": "Calculate Buffett Indicator (Market Cap / GDP)",
        "category": "calculation",
    },
    7: {
        "name": "analyze_stock_complete",
        "description": "Complete stock analysis (all calculations)",
        "category": "calculation",
    },
    8: {
        "name": "get_financial_statements",
        "description": "Get financial statements (BS, IS, CF)",
        "category": "data",
    },
    9: {
        "name": "get_company_info",
        "description": "Get company profile information",
        "category": "data",
    },
    10: {
        "name": "get_historical_prices",
        "description": "Get historical price data (OHLCV)",
        "category": "data",
    },
    11: {
        "name": "get_analyst_estimates",
        "description": "Get analyst estimates and price targets",
        "category": "data",
    },
    12: {
        "name": "stock_screener",
        "description": "Screen stocks with customizable filters",
        "category": "screening",
    },
    13: {
        "name": "get_ownership_analysis",
        "description": "Analyze insider & institutional ownership",
        "category": "analysis",
    },
    14: {
        "name": "get_dividend_analysis",
        "description": "Analyze dividend safety and growth",
        "category": "analysis",
    },
    15: {
        "name": "get_analyst_ratings",
        "description": "Get analyst consensus and price targets",
        "category": "analysis",
    },
    16: {
        "name": "get_risk_metrics",
        "description": "Comprehensive risk assessment (0-100)",
        "category": "analysis",
    },
}

# ===== HELPER FUNCTIONS =====

def get_test_cases(tool_id: int) -> list:
    """Get test cases for a specific tool."""
    test_map = {
        0: TOOL_0_TESTS,
        1: TOOL_1_TESTS,
        2: TOOL_2_TESTS,
        3: TOOL_3_TESTS,
        4: TOOL_4_TESTS,
        5: TOOL_5_TESTS,
        6: TOOL_6_TESTS,
        7: TOOL_7_TESTS,
        8: TOOL_8_TESTS,
        9: TOOL_9_TESTS,
        10: TOOL_10_TESTS,
        11: TOOL_11_TESTS,
        12: TOOL_12_TESTS,
        13: TOOL_13_TESTS,
        14: TOOL_14_TESTS,
        15: TOOL_15_TESTS,
        16: TOOL_16_TESTS,
    }
    return test_map.get(tool_id, [])


def get_tool_name(tool_id: int) -> str:
    """Get tool name by ID."""
    return TOOL_METADATA.get(tool_id, {}).get("name", "unknown")


def get_tool_description(tool_id: int) -> str:
    """Get tool description by ID."""
    return TOOL_METADATA.get(tool_id, {}).get("description", "")


def get_tool_category(tool_id: int) -> str:
    """Get tool category by ID."""
    return TOOL_METADATA.get(tool_id, {}).get("category", "unknown")
