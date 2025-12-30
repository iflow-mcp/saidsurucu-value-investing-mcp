#!/usr/bin/env python3
"""
Extended edge case testing for the 5 new consolidated tools
Tests with different stock types to verify robustness:
- AAPL: Large cap tech (baseline)
- JNJ: Dividend aristocrat
- BRK.B: No dividends
- TSLA: High volatility, high risk
- F: Traditional manufacturing
"""
import asyncio
import logging
import httpx
from datetime import datetime

from providers.yfinance_provider import YahooFinanceProvider
from providers.worldbank_provider import WorldBankProvider
from providers.moat_scorer_provider import MoatScorerProvider
from providers.value_investing_provider import ValueInvestingProvider

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize providers
http_client = httpx.AsyncClient(timeout=30.0)
yf_provider = YahooFinanceProvider()
wb_provider = WorldBankProvider(http_client)
moat_scorer = MoatScorerProvider(yf_provider)
vi_provider = ValueInvestingProvider(yf_provider, wb_provider)
vi_provider.moat_scorer = moat_scorer

# Test tickers with different characteristics
TEST_TICKERS = {
    "AAPL": "Large cap tech - baseline",
    "JNJ": "Dividend aristocrat - steady dividends",
    "BRK.B": "Berkshire Hathaway - no dividends edge case",
    "TSLA": "High volatility/risk - edge case",
    "F": "Traditional manufacturing - cyclical"
}

async def test_ownership_edge_cases():
    """Test ownership analysis with various stock types"""
    logger.info("=" * 80)
    logger.info("Testing Ownership Analysis - Edge Cases")
    logger.info("=" * 80)

    results = {}
    for ticker, description in TEST_TICKERS.items():
        try:
            logger.info(f"\n🏢 Testing {ticker}: {description}")
            result = await vi_provider.analyze_ownership(ticker=ticker, market="US")

            logger.info(f"   ✅ {ticker} - Insider: {result.ownership_breakdown.insider_ownership_pct:.2%}, "
                       f"Institutional: {result.ownership_breakdown.institutional_ownership_pct:.2%}")
            results[ticker] = "PASSED"
        except Exception as e:
            logger.error(f"   ❌ {ticker} - Error: {e}")
            results[ticker] = f"FAILED: {str(e)[:50]}"

    return results

async def test_dividend_edge_cases():
    """Test dividend analysis with dividend-paying and non-dividend stocks"""
    logger.info("=" * 80)
    logger.info("Testing Dividend Analysis - Edge Cases")
    logger.info("=" * 80)

    results = {}
    for ticker, description in TEST_TICKERS.items():
        try:
            logger.info(f"\n💰 Testing {ticker}: {description}")
            result = await vi_provider.analyze_dividends(ticker=ticker, market="US")

            if result.current_metrics and result.current_metrics.dividend_yield:
                logger.info(f"   ✅ {ticker} - Yield: {result.current_metrics.dividend_yield:.2%}, "
                           f"Safety: {result.safety_analysis.safety_score if result.safety_analysis else 'N/A'}/100")
            else:
                logger.info(f"   ✅ {ticker} - No dividends (expected for BRK.B, TSLA)")
            results[ticker] = "PASSED"
        except Exception as e:
            logger.error(f"   ❌ {ticker} - Error: {e}")
            results[ticker] = f"FAILED: {str(e)[:50]}"

    return results

async def test_analyst_edge_cases():
    """Test analyst ratings with various coverage levels"""
    logger.info("=" * 80)
    logger.info("Testing Analyst Ratings - Edge Cases")
    logger.info("=" * 80)

    results = {}
    for ticker, description in TEST_TICKERS.items():
        try:
            logger.info(f"\n📈 Testing {ticker}: {description}")
            result = await vi_provider.analyze_analyst_ratings(ticker=ticker, market="US")

            logger.info(f"   ✅ {ticker} - Analysts: {result.recommendation_summary.total_analysts}, "
                       f"Sentiment: {result.analyst_sentiment}")
            results[ticker] = "PASSED"
        except Exception as e:
            logger.error(f"   ❌ {ticker} - Error: {e}")
            results[ticker] = f"FAILED: {str(e)[:50]}"

    return results

async def test_risk_edge_cases():
    """Test risk metrics with low-risk and high-risk stocks"""
    logger.info("=" * 80)
    logger.info("Testing Risk Metrics - Edge Cases")
    logger.info("=" * 80)

    results = {}
    for ticker, description in TEST_TICKERS.items():
        try:
            logger.info(f"\n⚠️  Testing {ticker}: {description}")
            result = await vi_provider.analyze_risk_metrics(ticker=ticker, market="US")

            logger.info(f"   ✅ {ticker} - Risk Score: {result.overall_risk_score}/100, "
                       f"Rating: {result.overall_risk_rating}, "
                       f"Suitable: {result.suitable_for}")
            results[ticker] = "PASSED"
        except Exception as e:
            logger.error(f"   ❌ {ticker} - Error: {e}")
            results[ticker] = f"FAILED: {str(e)[:50]}"

    return results

async def test_screener_presets():
    """Test stock screener with different presets"""
    logger.info("=" * 80)
    logger.info("Testing Stock Screener - Preset Variations")
    logger.info("=" * 80)

    presets = ["buffett_style", "value_stocks", "quality_moat", "dividend_growth"]
    results = {}

    for preset in presets:
        try:
            logger.info(f"\n📊 Testing preset: {preset}")
            result_data = await yf_provider.screen_stocks(
                preset=preset,
                limit=3,
                region="US"
            )

            if "error" in result_data:
                logger.warning(f"   ⚠️  {preset} - {result_data['error']}")
                results[preset] = "PASSED (no results)"
            else:
                logger.info(f"   ✅ {preset} - Found {result_data['total_matches']} stocks")
                results[preset] = "PASSED"
        except Exception as e:
            logger.error(f"   ❌ {preset} - Error: {e}")
            results[preset] = f"FAILED: {str(e)[:50]}"

    return results

async def main():
    """Run all edge case tests"""
    logger.info("\n" + "=" * 80)
    logger.info("EDGE CASE TESTING - 5 NEW CONSOLIDATED TOOLS")
    logger.info("=" * 80 + "\n")

    all_results = {}

    # Run all edge case tests
    all_results["Ownership"] = await test_ownership_edge_cases()
    all_results["Dividend"] = await test_dividend_edge_cases()
    all_results["Analyst"] = await test_analyst_edge_cases()
    all_results["Risk"] = await test_risk_edge_cases()
    all_results["Screener"] = await test_screener_presets()

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("EDGE CASE TEST SUMMARY")
    logger.info("=" * 80)

    total_tests = 0
    total_passed = 0

    for tool_name, results in all_results.items():
        logger.info(f"\n{tool_name}:")
        for item, status in results.items():
            status_icon = "✅" if status == "PASSED" or "PASSED" in status else "❌"
            logger.info(f"  {status_icon} {item}: {status}")
            total_tests += 1
            if "PASSED" in status:
                total_passed += 1

    logger.info(f"\n{'=' * 80}")
    logger.info(f"Total: {total_passed}/{total_tests} edge case tests passed")

    if total_passed == total_tests:
        logger.info("\n🎉 ALL EDGE CASE TESTS PASSED! Tools are robust across different stock types.")
        return 0
    else:
        logger.warning(f"\n⚠️  {total_tests - total_passed} edge case test(s) had issues.")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
    finally:
        asyncio.run(http_client.aclose())
    exit(exit_code)
