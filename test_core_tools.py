"""
Core Tools Tests for Value Investing MCP Server
Tests for Tools 0-7: Search, Owner Earnings, Intrinsic Value, Moat,
                     Margin of Safety, Position Sizing, Buffett Indicator, Complete
"""
import time
import json
from fastmcp import Client

from test_configs import (
    TOOL_0_TESTS,
    TOOL_1_TESTS,
    TOOL_2_TESTS,
    TOOL_3_TESTS,
    TOOL_4_TESTS,
    TOOL_5_TESTS,
    TOOL_6_TESTS,
    TOOL_7_TESTS,
)
from test_utils import (
    print_tool_header,
    print_test_info,
    print_success,
    print_failure,
    print_tool_summary,
    format_currency,
    record_test_result,
    validate_owner_earnings,
    validate_intrinsic_value,
    validate_moat_score,
    validate_margin_of_safety,
    validate_position_size,
    validate_buffett_indicator,
)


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

            # Parse result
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
