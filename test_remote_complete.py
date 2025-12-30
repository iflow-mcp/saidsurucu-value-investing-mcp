"""
Complete Remote MCP Server Test Suite

Comprehensive testing of all 12 tools on the remote value-investing MCP server.
"""

import asyncio
import time
from typing import Any, Dict, Optional
from fastmcp import Client
from test_configs import *

# Remote server URL
REMOTE_SERVER_URL = "https://value-investing.fastmcp.app/mcp"

# Global test statistics
test_stats = {
    "total_tests": 0,
    "passed": 0,
    "failed": 0,
    "errors": [],
    "start_time": None,
    "end_time": None,
}


def print_header():
    print("=" * 70)
    print(" COMPLETE REMOTE MCP SERVER TEST SUITE")
    print(f" Server: {REMOTE_SERVER_URL}")
    print("=" * 70)
    print()


def print_tool_header(tool_id: int):
    tool_name = get_tool_name(tool_id)
    tool_desc = get_tool_description(tool_id)
    print("-" * 70)
    print(f"[TOOL {tool_id}] {tool_name}")
    print(f"Description: {tool_desc}")
    print("-" * 70)


def print_test_info(test_num: int, total: int, description: str):
    print(f"\nTest {test_num}/{total}: {description}")


def print_success(message: str, duration: float):
    print(f"  ✓ {message}")
    print(f"  Duration: {duration:.2f}s")


def print_failure(message: str, error: str, duration: float):
    print(f"  ✗ FAILED: {message}")
    print(f"  Error: {error[:100]}")  # Limit error length
    print(f"  Duration: {duration:.2f}s")


def print_tool_summary(passed: int, total: int):
    status = "✓" if passed == total else "✗"
    print(f"\nSummary: {passed}/{total} passed {status}\n")


def print_final_summary():
    print("=" * 70)
    print("FINAL SUMMARY")
    print("=" * 70)
    print(f"Total Tools Tested: 12")
    print(f"Total Test Cases: {test_stats['total_tests']}")
    print(f"Passed: {test_stats['passed']} ✓")
    print(f"Failed: {test_stats['failed']} ✗")

    if test_stats['start_time'] and test_stats['end_time']:
        duration = test_stats['end_time'] - test_stats['start_time']
        print(f"Total Duration: {duration:.2f}s")

    success_rate = (test_stats['passed'] / test_stats['total_tests'] * 100) if test_stats['total_tests'] > 0 else 0
    print(f"Success Rate: {success_rate:.1f}%")
    print("=" * 70)


def format_currency(amount: float) -> str:
    if abs(amount) >= 1_000_000_000:
        return f"${amount / 1_000_000_000:.2f}B"
    elif abs(amount) >= 1_000_000:
        return f"${amount / 1_000_000:.2f}M"
    else:
        return f"${amount:,.2f}"


def record_test_result(passed: bool, error_msg: Optional[str] = None):
    test_stats['total_tests'] += 1
    if passed:
        test_stats['passed'] += 1
    else:
        test_stats['failed'] += 1
        if error_msg:
            test_stats['errors'].append(error_msg)


def extract_result_data(result):
    try:
        if hasattr(result, 'content') and len(result.content) > 0:
            content = result.content[0]
            if hasattr(content, 'text'):
                text = content.text
                import json
                try:
                    return json.loads(text)
                except:
                    return text
            return str(content)
        return str(result)
    except Exception as e:
        return str(result)


async def test_tool_generic(client: Client, tool_id: int, tool_name: str, tests: list,
                            validate_fn=None, display_fn=None):
    """Generic tool test function."""
    print_tool_header(tool_id)

    passed = 0
    total = len(tests)

    for i, test in enumerate(tests, 1):
        # Create description
        if 'ticker' in test:
            desc = test['ticker']
            if 'period' in test:
                desc += f" ({test['period']})"
            if 'portfolio_size' in test and test['portfolio_size']:
                desc += f" (Portfolio: ${test['portfolio_size']:,.0f})"
        elif 'company_name' in test:
            desc = f"Searching '{test['company_name']}'"
        elif 'statement_type' in test:
            desc = f"{test['ticker']} - {test['statement_type']} ({test['period_type']})"
        else:
            desc = "Test"

        print_test_info(i, total, desc)

        start = time.time()
        try:
            # Remove test-specific fields before calling tool
            params = {k: v for k, v in test.items()
                     if not k.startswith('expected_') and k not in ['test_id']}

            result = await client.call_tool(tool_name, params)
            duration = time.time() - start

            data = extract_result_data(result)

            # Validate result
            is_valid = True
            error_msg = None

            if validate_fn:
                is_valid, error_msg = validate_fn(data, test)
            elif isinstance(data, dict):
                is_valid = True  # Basic validation - got a dict back

            if is_valid:
                if display_fn:
                    display_fn(data)
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                print_failure(desc, error_msg or "Validation failed", duration)
                record_test_result(False, f"Tool {tool_id} - {error_msg}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(desc, error_msg, duration)
            record_test_result(False, f"Tool {tool_id} - {error_msg}")

    print_tool_summary(passed, total)


def validate_search(data, test):
    if test['expected_ticker'] in str(data):
        return True, None
    return False, f"Expected ticker {test['expected_ticker']} not found"


def validate_owner_earnings(data, test):
    if isinstance(data, dict) and 'owner_earnings_usd' in data:
        return True, None
    return False, "Missing owner_earnings_usd field"


def display_owner_earnings(data):
    oe = data.get('owner_earnings_usd', 0)
    quality = data.get('quality_score', 'N/A')
    print(f"  Owner Earnings: {format_currency(float(oe))}")
    print(f"  Quality Score: {quality}")


def validate_intrinsic_value(data, test):
    if isinstance(data, dict) and 'intrinsic_value_per_share' in data:
        return True, None
    return False, "Missing intrinsic_value_per_share field"


def display_intrinsic_value(data):
    iv = data.get('intrinsic_value_per_share', 0)
    print(f"  Intrinsic Value: ${float(iv):.2f}/share")


def validate_moat_score(data, test):
    if isinstance(data, dict) and 'total_score' in data and 'moat_strength' in data:
        return True, None
    return False, "Missing total_score or moat_strength field"


def display_moat_score(data):
    score = data.get('total_score', 0)
    strength = data.get('moat_strength', 'N/A')
    print(f"  Moat Score: {score}/100")
    print(f"  Moat Strength: {strength}")


def validate_margin_of_safety(data, test):
    if isinstance(data, dict) and 'margin_of_safety_pct' in data and 'recommendation' in data:
        return True, None
    return False, "Missing margin_of_safety_pct or recommendation field"


def display_margin_of_safety(data):
    margin = data.get('margin_of_safety_pct', 0)
    rec = data.get('recommendation', 'N/A')
    print(f"  Margin of Safety: {margin:.1f}%")
    print(f"  Recommendation: {rec}")


def validate_position_size(data, test):
    if isinstance(data, dict) and 'recommended_position_pct' in data:
        return True, None
    return False, "Missing recommended_position_pct field"


def display_position_size(data):
    pos = data.get('recommended_position_pct', 0)
    print(f"  Position Size: {pos * 100:.1f}%")


def validate_buffett_indicator(data, test):
    if isinstance(data, dict) and 'buffett_indicator' in data:
        return True, None
    return False, "Missing buffett_indicator field"


def display_buffett_indicator(data):
    indicator = data.get('buffett_indicator', 0)
    interp = data.get('interpretation', 'N/A')
    print(f"  Buffett Indicator: {indicator:.1f}%")
    print(f"  Interpretation: {interp}")


def validate_complete_analysis(data, test):
    if isinstance(data, dict) and 'final_recommendation' in data:
        return True, None
    return False, "Missing final_recommendation field"


def display_complete_analysis(data):
    rec = data.get('final_recommendation', 'N/A')
    print(f"  Final Recommendation: {rec}")


def validate_financial_statements(data, test):
    if isinstance(data, dict) and 'statements' in data and len(data['statements']) > 0:
        return True, None
    return False, "No statements returned"


def display_financial_statements(data):
    count = len(data.get('statements', []))
    print(f"  Statements: {count} periods")


def validate_company_info(data, test):
    if isinstance(data, dict) and 'company_name' in data:
        return True, None
    return False, "Missing company_name field"


def display_company_info(data):
    name = data.get('company_name', 'N/A')
    sector = data.get('sector', 'N/A')
    print(f"  Company: {name}")
    print(f"  Sector: {sector}")


def validate_historical_prices(data, test):
    if isinstance(data, dict) and 'data_points' in data and len(data['data_points']) > 0:
        return True, None
    return False, "No data points returned"


def display_historical_prices(data):
    count = len(data.get('data_points', []))
    print(f"  Data Points: {count}")


def validate_analyst_estimates(data, test):
    if isinstance(data, dict) and 'target_price_mean' in data:
        return True, None
    return False, "Missing target_price_mean field"


def display_analyst_estimates(data):
    target = data.get('target_price_mean', 0)
    analysts = data.get('number_of_analysts', 0)
    print(f"  Target Price: ${float(target) if target else 0:.2f}")
    print(f"  Analysts: {analysts}")


async def run_all_tests():
    """Execute all 12 tool tests."""
    print_header()
    print(f"Starting test run at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    test_stats['start_time'] = time.time()

    client = Client(REMOTE_SERVER_URL)

    try:
        async with client:
            print("✓ Client connected to remote server (HTTP transport)")

            # List tools
            tools = await client.list_tools()
            print(f"✓ Server has {len(tools)} tools available")
            print()

            # Test all 12 tools
            await test_tool_generic(client, 0, "search_ticker", TOOL_0_TESTS,
                                   validate_search)

            await test_tool_generic(client, 1, "calculate_owner_earnings", TOOL_1_TESTS,
                                   validate_owner_earnings, display_owner_earnings)

            await test_tool_generic(client, 2, "calculate_intrinsic_value", TOOL_2_TESTS,
                                   validate_intrinsic_value, display_intrinsic_value)

            await test_tool_generic(client, 3, "calculate_moat_score", TOOL_3_TESTS,
                                   validate_moat_score, display_moat_score)

            await test_tool_generic(client, 4, "calculate_margin_of_safety", TOOL_4_TESTS,
                                   validate_margin_of_safety, display_margin_of_safety)

            await test_tool_generic(client, 5, "calculate_position_size", TOOL_5_TESTS,
                                   validate_position_size, display_position_size)

            await test_tool_generic(client, 6, "calculate_buffett_indicator", TOOL_6_TESTS,
                                   validate_buffett_indicator, display_buffett_indicator)

            await test_tool_generic(client, 7, "analyze_stock_complete", TOOL_7_TESTS,
                                   validate_complete_analysis, display_complete_analysis)

            await test_tool_generic(client, 8, "get_financial_statements", TOOL_8_TESTS,
                                   validate_financial_statements, display_financial_statements)

            await test_tool_generic(client, 9, "get_company_info", TOOL_9_TESTS,
                                   validate_company_info, display_company_info)

            await test_tool_generic(client, 10, "get_historical_prices", TOOL_10_TESTS,
                                   validate_historical_prices, display_historical_prices)

            await test_tool_generic(client, 11, "get_analyst_estimates", TOOL_11_TESTS,
                                   validate_analyst_estimates, display_analyst_estimates)

    except Exception as e:
        print(f"✗ Failed to connect to remote server: {e}")
        import traceback
        traceback.print_exc()

    test_stats['end_time'] = time.time()
    print_final_summary()


if __name__ == "__main__":
    asyncio.run(run_all_tests())
