"""
MCP Client Test Suite for Value Investing MCP Server

This script comprehensively tests all 17 tools in the value-investing-mcp server
using FastMCP's Client API with in-memory transport.

Test Organization:
- test_utils.py: Helper functions and validators
- test_core_tools.py: Tests for Tools 0-7 (Core calculations)
- test_analysis_tools.py: Tests for Tools 8-16 (Data and analysis)

Usage:
    python test_mcp_client.py
"""

import asyncio
import time
from fastmcp import Client
from value_investing_server import app

# Import utilities
from test_utils import (
    test_stats,
    print_header,
    print_final_summary,
    reset_test_stats,
)

# Import core tool tests (Tools 0-7)
from test_core_tools import (
    test_search_ticker,
    test_calculate_owner_earnings,
    test_calculate_intrinsic_value,
    test_calculate_moat_score,
    test_calculate_margin_of_safety,
    test_calculate_position_size,
    test_calculate_buffett_indicator,
    test_analyze_stock_complete,
)

# Import data and analysis tool tests (Tools 8-16)
from test_analysis_tools import (
    test_get_financial_statements,
    test_get_company_info,
    test_get_historical_prices,
    test_get_analyst_estimates,
    test_stock_screener,
    test_get_ownership_analysis,
    test_get_dividend_analysis,
    test_get_analyst_ratings,
    test_get_risk_metrics,
)


# ===== MAIN TEST RUNNER =====

async def run_all_tests():
    """Execute all 17 tool tests sequentially."""
    reset_test_stats()
    print_header()
    print(f"Starting test run at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Test Mode: ALL TOOLS (17 tools)")
    print()

    test_stats['start_time'] = time.time()

    # Initialize client with in-memory transport
    client = Client(app)

    async with client:
        print("Client connected to server (in-memory transport)")
        print()

        # Core Tools (0-7)
        await test_search_ticker(client)
        await test_calculate_owner_earnings(client)
        await test_calculate_intrinsic_value(client)
        await test_calculate_moat_score(client)
        await test_calculate_margin_of_safety(client)
        await test_calculate_position_size(client)
        await test_calculate_buffett_indicator(client)
        await test_analyze_stock_complete(client)

        # Data Tools (8-12)
        await test_get_financial_statements(client)
        await test_get_company_info(client)
        await test_get_historical_prices(client)
        await test_get_analyst_estimates(client)
        await test_stock_screener(client)

        # Analysis Tools (13-16)
        await test_get_ownership_analysis(client)
        await test_get_dividend_analysis(client)
        await test_get_analyst_ratings(client)
        await test_get_risk_metrics(client)

    test_stats['end_time'] = time.time()

    # Print final summary
    print_final_summary()


async def run_core_tests():
    """Execute only core tool tests (0-7)."""
    reset_test_stats()
    print_header()
    print(f"Starting test run at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Test Mode: CORE TOOLS (Tools 0-7)")
    print()

    test_stats['start_time'] = time.time()

    client = Client(app)

    async with client:
        print("Client connected to server (in-memory transport)")
        print()

        await test_search_ticker(client)
        await test_calculate_owner_earnings(client)
        await test_calculate_intrinsic_value(client)
        await test_calculate_moat_score(client)
        await test_calculate_margin_of_safety(client)
        await test_calculate_position_size(client)
        await test_calculate_buffett_indicator(client)
        await test_analyze_stock_complete(client)

    test_stats['end_time'] = time.time()
    print_final_summary()


async def run_analysis_tests():
    """Execute only data and analysis tool tests (8-16)."""
    reset_test_stats()
    print_header()
    print(f"Starting test run at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Test Mode: DATA & ANALYSIS TOOLS (Tools 8-16)")
    print()

    test_stats['start_time'] = time.time()

    client = Client(app)

    async with client:
        print("Client connected to server (in-memory transport)")
        print()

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
    print_final_summary()


# ===== ENTRY POINT =====

if __name__ == "__main__":
    asyncio.run(run_all_tests())
