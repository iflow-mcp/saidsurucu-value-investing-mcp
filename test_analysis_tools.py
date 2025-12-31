"""
Data and Analysis Tools Tests for Value Investing MCP Server
Tests for Tools 8-16: Financial Statements, Company Info, Historical Prices,
                      Analyst Estimates, Stock Screener, Ownership, Dividend,
                      Analyst Ratings, Risk Metrics
"""
import time
import json
from fastmcp import Client

from test_configs import (
    TOOL_8_TESTS,
    TOOL_9_TESTS,
    TOOL_10_TESTS,
    TOOL_11_TESTS,
    TOOL_12_TESTS,
    TOOL_13_TESTS,
    TOOL_14_TESTS,
    TOOL_15_TESTS,
    TOOL_16_TESTS,
)
from test_utils import (
    print_tool_header,
    print_test_info,
    print_success,
    print_failure,
    print_tool_summary,
    record_test_result,
)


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
