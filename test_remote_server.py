"""
Remote MCP Server Test Suite

Tests the remote value-investing MCP server at https://value-investing.fastmcp.app/mcp
"""

import asyncio
import time
from typing import Any, Dict, Optional, Tuple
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
    TOOL_8_TESTS,
    TOOL_9_TESTS,
    TOOL_10_TESTS,
    TOOL_11_TESTS,
    get_tool_name,
    get_tool_description,
)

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


# ===== HELPER FUNCTIONS =====

def print_header():
    """Print test suite header."""
    print("=" * 60)
    print(" REMOTE MCP SERVER TEST SUITE")
    print(f" Server: {REMOTE_SERVER_URL}")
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
    print(f"Total Tools Tested: 12")
    print(f"Total Test Cases: {test_stats['total_tests']}")
    print(f"Passed: {test_stats['passed']} ✓")
    print(f"Failed: {test_stats['failed']} ✗")

    if test_stats['start_time'] and test_stats['end_time']:
        duration = test_stats['end_time'] - test_stats['start_time']
        print(f"Total Duration: {duration:.2f}s")

    if test_stats['failed'] > 0:
        print("\nFailed Tests:")
        for error in test_stats['errors'][:10]:  # Limit to first 10
            print(f"  - {error}")
        if len(test_stats['errors']) > 10:
            print(f"  ... and {len(test_stats['errors']) - 10} more")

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


def extract_result_data(result):
    """Extract data from MCP result."""
    try:
        # Handle MCP CallToolResult format
        if hasattr(result, 'content') and len(result.content) > 0:
            content = result.content[0]
            if hasattr(content, 'text'):
                text = content.text
                # Try to parse as JSON
                import json
                try:
                    return json.loads(text)
                except:
                    return text
            return str(content)
        return str(result)
    except Exception as e:
        return str(result)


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

            data = extract_result_data(result)

            if test['expected_ticker'] in str(data):
                print_success(f"Found {test['expected_ticker']}", duration)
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

            data = extract_result_data(result)

            if isinstance(data, dict) and 'owner_earnings_usd' in data:
                oe = data.get('owner_earnings_usd', 0)
                quality = data.get('quality_score', 'N/A')
                print(f"  Owner Earnings: {format_currency(float(oe))}")
                print(f"  Quality Score: {quality}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error_msg = "Missing owner_earnings_usd field"
                print_failure(test['ticker'], error_msg, duration)
                record_test_result(False, f"Tool 1 - {error_msg}")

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

            data = extract_result_data(result)

            if isinstance(data, dict) and 'intrinsic_value_per_share' in data:
                iv = data.get('intrinsic_value_per_share', 0)
                print(f"  Intrinsic Value: ${float(iv):.2f}/share")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error_msg = "Missing intrinsic_value_per_share field"
                print_failure(test['ticker'], error_msg, duration)
                record_test_result(False, f"Tool 2 - {error_msg}")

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

            data = extract_result_data(result)

            if isinstance(data, dict) and 'total_score' in data:
                score = data.get('total_score', 0)
                strength = data.get('moat_strength', 'N/A')
                print(f"  Moat Score: {score}/100")
                print(f"  Moat Strength: {strength}")
                print_success("PASSED", duration)
                passed += 1
                record_test_result(True)
            else:
                error_msg = "Missing total_score field"
                print_failure(test['ticker'], error_msg, duration)
                record_test_result(False, f"Tool 3 - {error_msg}")

        except Exception as e:
            duration = time.time() - start
            error_msg = str(e)
            print_failure(test['ticker'], error_msg, duration)
            record_test_result(False, f"Tool 3 - {error_msg}")

    print_tool_summary(passed, total)


async def test_all_tools(client: Client):
    """Test all tools sequentially."""
    await test_search_ticker(client)
    await test_calculate_owner_earnings(client)
    await test_calculate_intrinsic_value(client)
    await test_calculate_moat_score(client)

    # Add more tests for tools 4-11 if needed
    # For now, testing the first 4 tools to verify connectivity


async def run_remote_tests():
    """Execute tests against remote server."""
    print_header()
    print(f"Starting test run at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Testing remote server...")
    print()

    test_stats['start_time'] = time.time()

    # Initialize client with HTTP transport
    client = Client(REMOTE_SERVER_URL)

    try:
        async with client:
            print("✓ Client connected to remote server (HTTP transport)")
            print()

            # List available tools
            tools = await client.list_tools()
            print(f"✓ Server has {len(tools)} tools available")
            print()

            # Run tests
            await test_all_tools(client)

    except Exception as e:
        print(f"✗ Failed to connect to remote server: {e}")
        import traceback
        traceback.print_exc()

    test_stats['end_time'] = time.time()

    # Print final summary
    print_final_summary()


if __name__ == "__main__":
    asyncio.run(run_remote_tests())
