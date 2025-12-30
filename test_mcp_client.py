"""
MCP Client Test Suite for Value Investing MCP Server

This script comprehensively tests all 17 tools in the value-investing-mcp server
using FastMCP's Client API with in-memory transport.

Usage:
    python test_mcp_client.py
"""

import asyncio
import time
from typing import Any, Dict, List, Optional, Tuple
from fastmcp import Client
from value_investing_server import app
from test_configs import (
    PRIMARY_TICKERS,
    TOOL_0_TESTS,
    TOOL_1_TESTS,
    TOOL_2_TESTS,
    TOOL_3_TESTS,
    TOOL_4_TESTS,
    TOOL_5_TESTS,
    TOOL_6_TESTS,
    TOOL_7_TESTS,
    TOOL_8_TESTS,
    TOOL_9_TESTS,
    TOOL_10_TESTS,
    TOOL_11_TESTS,
    TOOL_12_TESTS,
    TOOL_13_TESTS,
    TOOL_14_TESTS,
    TOOL_15_TESTS,
    TOOL_16_TESTS,
    TOOL_METADATA,
    VALIDATION_RULES,
    get_tool_name,
    get_tool_description,
)

# Global test statistics
test_stats = {
    "total_tests": 0,
    "passed": 0,
    "failed": 0,
    "errors": [],
    "start_time": None,
    "end_time": None,
}


# ===== HELPER FUNCTIONS =====

def print_header():
    """Print test suite header."""
    print("=" * 60)
    print(" VALUE INVESTING MCP CLIENT - TEST SUITE")
    print("=" * 60)
    print()


def print_tool_header(tool_id: int):
    """Print tool section header."""
    tool_name = get_tool_name(tool_id)
    tool_desc = get_tool_description(tool_id)
    print("-" * 60)
    print(f"[TOOL {tool_id}] {tool_name}")
    print(f"Description: {tool_desc}")
    print("-" * 60)


def print_test_info(test_num: int, total: int, description: str):
    """Print test case info."""
    print(f"\nTest {test_num}/{total}: {description}")


def print_success(message: str, duration: float):
    """Print success message."""
    print(f"  ✓ {message}")
    print(f"  Duration: {duration:.2f}s")


def print_failure(message: str, error: str, duration: float):
    """Print failure message."""
    print(f"  ✗ FAILED: {message}")
    print(f"  Error: {error}")
    print(f"  Duration: {duration:.2f}s")


def print_tool_summary(passed: int, total: int):
    """Print tool test summary."""
    status = "✓" if passed == total else "✗"
    print(f"\nSummary: {passed}/{total} passed {status}\n")


def print_final_summary():
    """Print final test suite summary."""
    print("=" * 60)
    print("FINAL SUMMARY")
    print("=" * 60)
    print(f"Total Tools Tested: 17")
    print(f"Total Test Cases: {test_stats['total_tests']}")
    print(f"Passed: {test_stats['passed']} ✓")
    print(f"Failed: {test_stats['failed']} ✗")

    if test_stats['start_time'] and test_stats['end_time']:
        duration = test_stats['end_time'] - test_stats['start_time']
        print(f"Total Duration: {duration:.2f}s")

    if test_stats['failed'] > 0:
        print("\nFailed Tests:")
        for error in test_stats['errors']:
            print(f"  - {error}")

    print("=" * 60)


def format_currency(amount: float) -> str:
    """Format currency in billions."""
    if abs(amount) >= 1_000_000_000:
        return f"${amount / 1_000_000_000:.2f}B"
    elif abs(amount) >= 1_000_000:
        return f"${amount / 1_000_000:.2f}M"
    else:
        return f"${amount:,.2f}"


def record_test_result(passed: bool, error_msg: Optional[str] = None):
    """Record test result in global statistics."""
    test_stats['total_tests'] += 1
    if passed:
        test_stats['passed'] += 1
    else:
        test_stats['failed'] += 1
        if error_msg:
            test_stats['errors'].append(error_msg)


# ===== VALIDATION FUNCTIONS =====

def validate_owner_earnings(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate owner earnings result."""
    try:
        rules = VALIDATION_RULES['owner_earnings']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate quality score
        if result['quality_score'] not in rules['quality_scores']:
            return False, f"Invalid quality score: {result['quality_score']}"

        # Validate OE ratio
        if result['oe_to_net_income_ratio'] < rules['min_oe_ratio']:
            return False, f"OE ratio too low: {result['oe_to_net_income_ratio']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_intrinsic_value(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate intrinsic value result."""
    try:
        rules = VALIDATION_RULES['intrinsic_value']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate IV per share
        if result['intrinsic_value_per_share'] <= 0:
            return False, "Intrinsic value must be positive"

        # Validate projections count
        if len(result['projections']) != rules['projections_count']:
            return False, f"Expected {rules['projections_count']} projections, got {len(result['projections'])}"

        # Validate growth rate
        if not (rules['min_growth_rate'] <= result['growth_rate_y1_5'] <= rules['max_growth_rate']):
            return False, f"Growth rate out of range: {result['growth_rate_y1_5']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_moat_score(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate moat score result."""
    try:
        rules = VALIDATION_RULES['moat_score']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate score range
        if not (rules['min_score'] <= result['total_score'] <= rules['max_score']):
            return False, f"Score out of range: {result['total_score']}"

        # Validate strength
        if result['moat_strength'] not in rules['strength_options']:
            return False, f"Invalid moat strength: {result['moat_strength']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_margin_of_safety(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate margin of safety result."""
    try:
        rules = VALIDATION_RULES['margin_of_safety']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate recommendation
        if result['recommendation'] not in rules['recommendations']:
            return False, f"Invalid recommendation: {result['recommendation']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_position_size(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate position size result."""
    try:
        rules = VALIDATION_RULES['position_size']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate position range
        if not (rules['min_position'] <= result['recommended_position_pct'] <= rules['max_position']):
            return False, f"Position out of range: {result['recommended_position_pct']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_buffett_indicator(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate Buffett indicator result."""
    try:
        rules = VALIDATION_RULES['buffett_indicator']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate indicator is positive
        if result['buffett_indicator'] < rules['min_indicator']:
            return False, f"Indicator must be positive: {result['buffett_indicator']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


# ===== TOOL TEST FUNCTIONS =====

async def test_search_ticker(client: Client):
    """Test tool 0: search_ticker"""
    print_tool_header(0)

    passed = 0
    total = len(TOOL_0_TESTS)

    for i, test in enumerate(TOOL_0_TESTS, 1):
        print_test_info(i, total, f"Searching '{test['company_name']}'")

        start = time.time()
        try:
            result = await client.call_tool("search_ticker", {"company_name": test['company_name']})
            duration = time.time() - start

            # Extract result data
            data = result.content[0].text if hasattr(result, 'content') else result

            # Basic validation
            if test['expected_ticker'] in str(data):
                print_success(f"Found {test['expected_ticker']} - {test['expected_name']}", duration)
                passed += 1
                record_test_result(True)
            else:
                error_msg = f"Expected ticker {test['expected_ticker']} not found"
                print_failure(test['company_name'], error_msg, duration)
                record_test_result(False, f"Tool 0 - {error_msg}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['company_name'], error_msg, duration)
            record_test_result(False, f"Tool 0 - {error_msg}")

    print_tool_summary(passed, total)


async def test_calculate_owner_earnings(client: Client):
    """Test tool 1: calculate_owner_earnings"""
    print_tool_header(1)

    passed = 0
    total = len(TOOL_1_TESTS)

    for i, test in enumerate(TOOL_1_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']} ({test['period']})")

        start = time.time()
        try:
            result = await client.call_tool("calculate_owner_earnings", {
                "ticker": test['ticker'],
                "period": test['period']
            })
            duration = time.time() - start

            # Extract result data
            data = result.content[0].text if hasattr(result, 'content') else result

            # Parse result (assuming it's a dict or JSON string)
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate
            is_valid, error = validate_owner_earnings(data)

            if is_valid:
                oe = data.get('owner_earnings_usd', 0)
                quality = data.get('quality_score', 'N/A')
                ratio = data.get('oe_to_net_income_ratio', 0)

                print(f"  Owner Earnings: {format_currency(oe)}")
                print(f"  Quality Score: {quality}")
                print(f"  OE/NI Ratio: {ratio:.2f}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 1 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 1 - {error_msg}")

    print_tool_summary(passed, total)


async def test_calculate_intrinsic_value(client: Client):
    """Test tool 2: calculate_intrinsic_value"""
    print_tool_header(2)

    passed = 0
    total = len(TOOL_2_TESTS)

    for i, test in enumerate(TOOL_2_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']}")

        start = time.time()
        try:
            result = await client.call_tool("calculate_intrinsic_value", {
                "ticker": test['ticker'],
                "owner_earnings": test['owner_earnings'],
                "discount_rate": test['discount_rate']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate
            is_valid, error = validate_intrinsic_value(data)

            if is_valid:
                iv = data.get('intrinsic_value_per_share', 0)
                growth = data.get('growth_rate_y1_5', 0)

                print(f"  Intrinsic Value: ${iv:.2f}/share")
                print(f"  Growth Rate (Y1-5): {growth * 100:.1f}%")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 2 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 2 - {error_msg}")

    print_tool_summary(passed, total)


async def test_calculate_moat_score(client: Client):
    """Test tool 3: calculate_moat_score"""
    print_tool_header(3)

    passed = 0
    total = len(TOOL_3_TESTS)

    for i, test in enumerate(TOOL_3_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']}")

        start = time.time()
        try:
            result = await client.call_tool("calculate_moat_score", {"ticker": test['ticker']})
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate
            is_valid, error = validate_moat_score(data)

            if is_valid:
                score = data.get('total_score', 0)
                strength = data.get('moat_strength', 'N/A')

                print(f"  Moat Score: {score}/100")
                print(f"  Moat Strength: {strength}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 3 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 3 - {error_msg}")

    print_tool_summary(passed, total)


async def test_calculate_margin_of_safety(client: Client):
    """Test tool 4: calculate_margin_of_safety"""
    print_tool_header(4)

    passed = 0
    total = len(TOOL_4_TESTS)

    for i, test in enumerate(TOOL_4_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']}")

        start = time.time()
        try:
            result = await client.call_tool("calculate_margin_of_safety", {
                "ticker": test['ticker'],
                "intrinsic_value": test['intrinsic_value'],
                "moat_score": test['moat_score']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate
            is_valid, error = validate_margin_of_safety(data)

            if is_valid:
                margin = data.get('margin_of_safety_pct', 0)
                recommendation = data.get('recommendation', 'N/A')

                print(f"  Margin of Safety: {margin:.1f}%")
                print(f"  Recommendation: {recommendation}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 4 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 4 - {error_msg}")

    print_tool_summary(passed, total)


async def test_calculate_position_size(client: Client):
    """Test tool 5: calculate_position_size"""
    print_tool_header(5)

    passed = 0
    total = len(TOOL_5_TESTS)

    for i, test in enumerate(TOOL_5_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']} (Portfolio: ${test['portfolio_size']:,.0f})")

        start = time.time()
        try:
            result = await client.call_tool("calculate_position_size", {
                "ticker": test['ticker'],
                "portfolio_size": test['portfolio_size'],
                "margin_of_safety": test['margin_of_safety'],
                "moat_score": test['moat_score']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate
            is_valid, error = validate_position_size(data)

            if is_valid:
                position_pct = data.get('recommended_position_pct', 0)
                position_amt = position_pct * test['portfolio_size']

                print(f"  Position Size: {position_pct * 100:.1f}% (${position_amt:,.0f})")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 5 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 5 - {error_msg}")

    print_tool_summary(passed, total)


async def test_calculate_buffett_indicator(client: Client):
    """Test tool 6: calculate_buffett_indicator"""
    print_tool_header(6)

    passed = 0
    total = len(TOOL_6_TESTS)

    for i, test in enumerate(TOOL_6_TESTS, 1):
        print_test_info(i, total, "US Market Valuation")

        start = time.time()
        try:
            result = await client.call_tool("calculate_buffett_indicator", {})
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate
            is_valid, error = validate_buffett_indicator(data)

            if is_valid:
                indicator = data.get('buffett_indicator', 0)
                interpretation = data.get('interpretation', 'N/A')

                print(f"  Buffett Indicator: {indicator:.1f}%")
                print(f"  Interpretation: {interpretation}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                print_failure("Buffett Indicator", error, duration)
                record_test_result(False, f"Tool 6 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure("Buffett Indicator", error_msg, duration)
            record_test_result(False, f"Tool 6 - {error_msg}")

    print_tool_summary(passed, total)


async def test_analyze_stock_complete(client: Client):
    """Test tool 7: analyze_stock_complete"""
    print_tool_header(7)

    passed = 0
    total = len(TOOL_7_TESTS)

    for i, test in enumerate(TOOL_7_TESTS, 1):
        portfolio_info = f" (Portfolio: ${test['portfolio_size']:,.0f})" if test['portfolio_size'] else ""
        print_test_info(i, total, f"{test['ticker']}{portfolio_info}")

        start = time.time()
        try:
            result = await client.call_tool("analyze_stock_complete", {
                "ticker": test['ticker'],
                "portfolio_size": test['portfolio_size']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Check if all sub-results are present
            required_keys = ['owner_earnings', 'intrinsic_value', 'moat_score', 'margin_of_safety', 'final_recommendation']
            missing_keys = [key for key in required_keys if key not in data]

            if not missing_keys:
                recommendation = data.get('final_recommendation', 'N/A')
                print(f"  Final Recommendation: {recommendation}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Missing required keys: {', '.join(missing_keys)}"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 7 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 7 - {error_msg}")

    print_tool_summary(passed, total)


async def test_get_financial_statements(client: Client):
    """Test tool 8: get_financial_statements"""
    print_tool_header(8)

    passed = 0
    total = len(TOOL_8_TESTS)

    for i, test in enumerate(TOOL_8_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']} - {test['statement_type']} ({test['period_type']})")

        start = time.time()
        try:
            result = await client.call_tool("get_financial_statements", {
                "ticker": test['ticker'],
                "statement_type": test['statement_type'],
                "period_type": test['period_type']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate data structure
            if 'statements' in data and len(data['statements']) >= test['expected_min_periods']:
                print(f"  Periods Retrieved: {len(data['statements'])}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Expected at least {test['expected_min_periods']} periods"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 8 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 8 - {error_msg}")

    print_tool_summary(passed, total)


async def test_get_company_info(client: Client):
    """Test tool 9: get_company_info"""
    print_tool_header(9)

    passed = 0
    total = len(TOOL_9_TESTS)

    for i, test in enumerate(TOOL_9_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']}")

        start = time.time()
        try:
            result = await client.call_tool("get_company_info", {"ticker": test['ticker']})
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate required fields
            missing_fields = [field for field in test['expected_fields'] if field not in data or not data[field]]

            if not missing_fields:
                print(f"  Company: {data.get('company_name', 'N/A')}")
                print(f"  Sector: {data.get('sector', 'N/A')}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Missing fields: {', '.join(missing_fields)}"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 9 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 9 - {error_msg}")

    print_tool_summary(passed, total)


async def test_get_historical_prices(client: Client):
    """Test tool 10: get_historical_prices"""
    print_tool_header(10)

    passed = 0
    total = len(TOOL_10_TESTS)

    for i, test in enumerate(TOOL_10_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']} ({test['period']}, {test['interval']})")

        start = time.time()
        try:
            result = await client.call_tool("get_historical_prices", {
                "ticker": test['ticker'],
                "period": test['period'],
                "interval": test['interval']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate data points
            if 'data_points' in data and len(data['data_points']) >= test['expected_min_data_points']:
                print(f"  Data Points: {len(data['data_points'])}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Expected at least {test['expected_min_data_points']} data points"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 10 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 10 - {error_msg}")

    print_tool_summary(passed, total)


async def test_get_analyst_estimates(client: Client):
    """Test tool 11: get_analyst_estimates"""
    print_tool_header(11)

    passed = 0
    total = len(TOOL_11_TESTS)

    for i, test in enumerate(TOOL_11_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']}")

        start = time.time()
        try:
            result = await client.call_tool("get_analyst_estimates", {"ticker": test['ticker']})
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate required fields
            missing_fields = [field for field in test['expected_fields'] if field not in data]

            if not missing_fields:
                print(f"  Analysts: {data.get('number_of_analysts', 'N/A')}")
                target_price = data.get('target_price_mean')
                target_price_str = f"${float(target_price):.2f}" if target_price else "N/A"
                print(f"  Target Price: {target_price_str}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Missing fields: {', '.join(missing_fields)}"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 11 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 11 - {error_msg}")

    print_tool_summary(passed, total)


async def test_stock_screener(client: Client):
    """Test tool 12: stock_screener"""
    print_tool_header(12)

    passed = 0
    total = len(TOOL_12_TESTS)

    for i, test in enumerate(TOOL_12_TESTS, 1):
        print_test_info(i, total, f"Preset: {test['preset']} (Region: {test['region']}, Limit: {test['limit']})")

        start = time.time()
        try:
            result = await client.call_tool("stock_screener", {
                "preset": test['preset'],
                "limit": test['limit'],
                "region": test['region']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate stocks returned
            if 'stocks' in data and len(data['stocks']) >= test['expected_min_stocks']:
                print(f"  Stocks Found: {len(data['stocks'])}")
                print(f"  Preset Used: {data.get('preset_used', 'N/A')}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Expected at least {test['expected_min_stocks']} stocks"
                print_failure(test['preset'], error, duration)
                record_test_result(False, f"Tool 12 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['preset'], error_msg, duration)
            record_test_result(False, f"Tool 12 - {error_msg}")

    print_tool_summary(passed, total)


async def test_get_ownership_analysis(client: Client):
    """Test tool 13: get_ownership_analysis"""
    print_tool_header(13)

    passed = 0
    total = len(TOOL_13_TESTS)

    for i, test in enumerate(TOOL_13_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']} ({test['market']})")

        start = time.time()
        try:
            result = await client.call_tool("get_ownership_analysis", {
                "ticker": test['ticker'],
                "market": test['market']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate required fields
            missing_fields = [field for field in test['expected_fields'] if field not in data]

            if not missing_fields:
                ownership = data.get('ownership_breakdown', {})
                insider_pct = ownership.get('insider_ownership_pct', 0)
                institutional_pct = ownership.get('institutional_ownership_pct', 0)

                print(f"  Insider: {insider_pct * 100:.1f}%")
                print(f"  Institutional: {institutional_pct * 100:.1f}%")
                print(f"  Investment Signal: {data.get('investment_signal', 'N/A')}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Missing fields: {', '.join(missing_fields)}"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 13 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 13 - {error_msg}")

    print_tool_summary(passed, total)


async def test_get_dividend_analysis(client: Client):
    """Test tool 14: get_dividend_analysis"""
    print_tool_header(14)

    passed = 0
    total = len(TOOL_14_TESTS)

    for i, test in enumerate(TOOL_14_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']} ({test['market']})")

        start = time.time()
        try:
            result = await client.call_tool("get_dividend_analysis", {
                "ticker": test['ticker'],
                "market": test['market']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate required fields
            missing_fields = [field for field in test['expected_fields'] if field not in data]

            if not missing_fields:
                current_metrics = data.get('current_metrics', {})
                dividend_yield = current_metrics.get('dividend_yield')

                if dividend_yield:
                    print(f"  Dividend Yield: {dividend_yield * 100:.2f}%")
                else:
                    print(f"  Dividend Yield: N/A (no dividends)")
                print(f"  Investor Suitability: {data.get('investor_suitability', 'N/A')}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Missing fields: {', '.join(missing_fields)}"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 14 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 14 - {error_msg}")

    print_tool_summary(passed, total)


async def test_get_analyst_ratings(client: Client):
    """Test tool 15: get_analyst_ratings"""
    print_tool_header(15)

    passed = 0
    total = len(TOOL_15_TESTS)

    for i, test in enumerate(TOOL_15_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']} ({test['market']})")

        start = time.time()
        try:
            result = await client.call_tool("get_analyst_ratings", {
                "ticker": test['ticker'],
                "market": test['market']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate required fields
            missing_fields = [field for field in test['expected_fields'] if field not in data]

            if not missing_fields:
                recommendation_summary = data.get('recommendation_summary', {})
                price_targets = data.get('price_targets', {})

                print(f"  Total Analysts: {recommendation_summary.get('total_analysts', 'N/A')}")
                print(f"  Target Price: ${price_targets.get('target_mean', 0):.2f}")
                print(f"  Analyst Sentiment: {data.get('analyst_sentiment', 'N/A')}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Missing fields: {', '.join(missing_fields)}"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 15 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 15 - {error_msg}")

    print_tool_summary(passed, total)


async def test_get_risk_metrics(client: Client):
    """Test tool 16: get_risk_metrics"""
    print_tool_header(16)

    passed = 0
    total = len(TOOL_16_TESTS)

    for i, test in enumerate(TOOL_16_TESTS, 1):
        print_test_info(i, total, f"{test['ticker']} ({test['market']})")

        start = time.time()
        try:
            result = await client.call_tool("get_risk_metrics", {
                "ticker": test['ticker'],
                "market": test['market']
            })
            duration = time.time() - start

            # Extract and parse result
            data = result.content[0].text if hasattr(result, 'content') else result
            import json
            if isinstance(data, str):
                data = json.loads(data)

            # Validate required fields
            missing_fields = [field for field in test['expected_fields'] if field not in data]

            if not missing_fields:
                print(f"  Risk Score: {data.get('overall_risk_score', 'N/A')}/100")
                print(f"  Risk Rating: {data.get('overall_risk_rating', 'N/A')}")
                print(f"  Suitable For: {data.get('suitable_for', 'N/A')}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error = f"Missing fields: {', '.join(missing_fields)}"
                print_failure(test['ticker'], error, duration)
                record_test_result(False, f"Tool 16 - {error}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 16 - {error_msg}")

    print_tool_summary(passed, total)


# ===== MAIN TEST RUNNER =====

async def run_all_tests():
    """Execute all 17 tool tests sequentially."""
    print_header()
    print(f"Starting test run at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Test Mode: ALL TOOLS (17 tools)")
    print()

    test_stats['start_time'] = time.time()

    # Initialize client with in-memory transport
    client = Client(app)

    async with client:
        print("✓ Client connected to server (in-memory transport)")
        print()

        # Run all 17 tool tests sequentially
        await test_search_ticker(client)
        await test_calculate_owner_earnings(client)
        await test_calculate_intrinsic_value(client)
        await test_calculate_moat_score(client)
        await test_calculate_margin_of_safety(client)
        await test_calculate_position_size(client)
        await test_calculate_buffett_indicator(client)
        await test_analyze_stock_complete(client)
        await test_get_financial_statements(client)
        await test_get_company_info(client)
        await test_get_historical_prices(client)
        await test_get_analyst_estimates(client)
        await test_stock_screener(client)
        await test_get_ownership_analysis(client)
        await test_get_dividend_analysis(client)
        await test_get_analyst_ratings(client)
        await test_get_risk_metrics(client)

    test_stats['end_time'] = time.time()

    # Print final summary
    print_final_summary()


# ===== ENTRY POINT =====

if __name__ == "__main__":
    asyncio.run(run_all_tests())
