#!/usr/bin/env python3
"""
Test script for the 5 new consolidated tools (Tools 12-16)
Tests with AAPL ticker to verify all tools work correctly
"""
import asyncio
import logging
import httpx
from datetime import datetime

from providers.yfinance_provider import YahooFinanceProvider
from providers.worldbank_provider import WorldBankProvider
from providers.moat_scorer_provider import MoatScorerProvider
from providers.value_investing_provider import ValueInvestingProvider

from models import (
    StockScreenerSonucu,
    OwnershipAnalysisSonucu,
    DividendAnalysisSonucu,
    AnalystRatingsSonucu,
    RiskMetricsSonucu,
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize providers
http_client = httpx.AsyncClient(timeout=30.0)
yf_provider = YahooFinanceProvider()
wb_provider = WorldBankProvider(http_client)
moat_scorer = MoatScorerProvider(yf_provider)
vi_provider = ValueInvestingProvider(yf_provider, wb_provider)
vi_provider.moat_scorer = moat_scorer

async def test_tool_12_stock_screener():
    """Test Tool 12: stock_screener"""
    logger.info("=" * 80)
    logger.info("Testing Tool 12: stock_screener")
    logger.info("=" * 80)

    try:
        logger.info(f"\n📊 Running Stock Screener with 'buffett_style' preset...")

        # Test with buffett_style preset
        result_data = await yf_provider.screen_stocks(
            preset="buffett_style",
            limit=5,
            region="US"
        )

        result = StockScreenerSonucu(**result_data)

        logger.info("✅ SUCCESS - Stock Screener")
        logger.info(f"   Preset Used: {result.preset_used}")
        logger.info(f"   Total Matches: {result.total_matches}")
        logger.info(f"   Stocks Returned: {len(result.stocks)}")
        logger.info(f"   Filters Applied: {len(result.filters_applied)} filters")

        if result.stocks:
            logger.info(f"   Sample Stock: {result.stocks[0].ticker} - {result.stocks[0].company_name}")
            logger.info(f"   Sample Score: {result.stocks[0].score}")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Stock Screener: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

async def test_tool_13_ownership_analysis():
    """Test Tool 13: get_ownership_analysis"""
    logger.info("=" * 80)
    logger.info("Testing Tool 13: get_ownership_analysis")
    logger.info("=" * 80)

    ticker = "AAPL"

    try:
        logger.info(f"\n🏢 Analyzing Ownership for {ticker}...")

        result = await vi_provider.analyze_ownership(ticker=ticker, market="US")

        logger.info("✅ SUCCESS - Ownership Analysis")
        logger.info(f"   Ticker: {result.ticker}")
        logger.info(f"   Insider Ownership: {result.ownership_breakdown.insider_ownership_pct:.2%}")
        logger.info(f"   Institutional Ownership: {result.ownership_breakdown.institutional_ownership_pct:.2%}")
        logger.info(f"   Ownership Quality: {result.ownership_breakdown.ownership_quality}")
        logger.info(f"   Concentration Risk: {result.ownership_breakdown.concentration_risk}")

        if result.insider_activity_summary:
            logger.info(f"   Net Insider Activity: {result.insider_activity_summary.net_insider_activity}")
            logger.info(f"   Insider Buying Signal: {result.insider_activity_summary.insider_buying_signal}")
            logger.info(f"   Confidence Level: {result.insider_activity_summary.confidence_level}")

        logger.info(f"   Investment Signal: {result.investment_signal}")
        logger.info(f"   Top Institutional Holders: {len(result.ownership_breakdown.top_institutional_holders)}")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Ownership Analysis: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

async def test_tool_14_dividend_analysis():
    """Test Tool 14: get_dividend_analysis"""
    logger.info("=" * 80)
    logger.info("Testing Tool 14: get_dividend_analysis")
    logger.info("=" * 80)

    ticker = "JNJ"  # Johnson & Johnson - known dividend aristocrat

    try:
        logger.info(f"\n💰 Analyzing Dividends for {ticker}...")

        result = await vi_provider.analyze_dividends(ticker=ticker, market="US")

        logger.info("✅ SUCCESS - Dividend Analysis")
        logger.info(f"   Ticker: {result.ticker}")

        if result.current_metrics:
            if result.current_metrics.dividend_yield:
                logger.info(f"   Current Yield: {result.current_metrics.dividend_yield:.2%}")
            if result.current_metrics.dividend_rate:
                logger.info(f"   Dividend Rate: ${result.current_metrics.dividend_rate:.2f}")
            if result.current_metrics.payout_ratio:
                logger.info(f"   Payout Ratio: {result.current_metrics.payout_ratio:.2%}")

        if result.growth_analysis:
            if result.growth_analysis.dividend_growth_1y is not None:
                logger.info(f"   1-Year Growth: {result.growth_analysis.dividend_growth_1y:.2%}")
            if result.growth_analysis.dividend_growth_3y is not None:
                logger.info(f"   3-Year CAGR: {result.growth_analysis.dividend_growth_3y:.2%}")
            if result.growth_analysis.dividend_growth_5y is not None:
                logger.info(f"   5-Year CAGR: {result.growth_analysis.dividend_growth_5y:.2%}")
            logger.info(f"   Consecutive Increases: {result.growth_analysis.consecutive_increases} years")
            logger.info(f"   Growth Quality: {result.growth_analysis.growth_quality}")

        if result.safety_analysis:
            logger.info(f"   Safety Score: {result.safety_analysis.safety_score}/100")
            logger.info(f"   Safety Rating: {result.safety_analysis.safety_rating}")

        logger.info(f"   Investor Suitability: {result.investor_suitability}")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Dividend Analysis: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

async def test_tool_15_analyst_ratings():
    """Test Tool 15: get_analyst_ratings"""
    logger.info("=" * 80)
    logger.info("Testing Tool 15: get_analyst_ratings")
    logger.info("=" * 80)

    ticker = "AAPL"

    try:
        logger.info(f"\n📈 Analyzing Analyst Ratings for {ticker}...")

        result = await vi_provider.analyze_analyst_ratings(ticker=ticker, market="US")

        logger.info("✅ SUCCESS - Analyst Ratings")
        logger.info(f"   Ticker: {result.ticker}")
        logger.info(f"   Current Price: ${result.price_targets.current_price:.2f}")

        if result.recommendation_summary:
            logger.info(f"   Total Analysts: {result.recommendation_summary.total_analysts}")
            logger.info(f"   Strong Buy: {result.recommendation_summary.strong_buy_count}")
            logger.info(f"   Buy: {result.recommendation_summary.buy_count}")
            logger.info(f"   Hold: {result.recommendation_summary.hold_count}")
            logger.info(f"   Sell: {result.recommendation_summary.sell_count}")
            logger.info(f"   Consensus Strength: {result.recommendation_summary.consensus_strength}")

        if result.price_targets:
            logger.info(f"   Target Price (Mean): ${result.price_targets.target_mean:.2f}")
            logger.info(f"   Upside Potential: {result.price_targets.upside_pct:.2%}")

        logger.info(f"   Analyst Sentiment: {result.analyst_sentiment}")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Analyst Ratings: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

async def test_tool_16_risk_metrics():
    """Test Tool 16: get_risk_metrics"""
    logger.info("=" * 80)
    logger.info("Testing Tool 16: get_risk_metrics")
    logger.info("=" * 80)

    ticker = "AAPL"

    try:
        logger.info(f"\n⚠️  Analyzing Risk Metrics for {ticker}...")

        result = await vi_provider.analyze_risk_metrics(ticker=ticker, market="US")

        logger.info("✅ SUCCESS - Risk Metrics")
        logger.info(f"   Ticker: {result.ticker}")

        if result.governance_risk:
            logger.info(f"   Governance Risk: {result.governance_risk.overall_governance_risk}/100")
            logger.info(f"   Governance Quality: {result.governance_risk.governance_quality}")

        if result.short_interest:
            logger.info(f"   Short Interest: {result.short_interest.short_percent_of_float:.2%}")
            logger.info(f"   Squeeze Potential: {result.short_interest.short_squeeze_potential}")
            logger.info(f"   Short Sentiment: {result.short_interest.short_sentiment}")

        if result.volatility:
            logger.info(f"   Beta: {result.volatility.beta:.2f}")
            logger.info(f"   52-Week Range Position: {result.volatility.price_position}")
            logger.info(f"   Volatility Rating: {result.volatility.volatility_rating}")

        if result.financial_health:
            logger.info(f"   Altman Z-Score: {result.financial_health.altman_z_score:.2f}" if result.financial_health.altman_z_score else "   Altman Z-Score: N/A")
            logger.info(f"   Solvency Risk: {result.financial_health.solvency_risk}")
            logger.info(f"   Leverage Risk: {result.financial_health.leverage_risk}")
            logger.info(f"   Liquidity Risk: {result.financial_health.liquidity_risk}")

        logger.info(f"   Overall Risk Score: {result.overall_risk_score}/100 (lower is better)")
        logger.info(f"   Risk Rating: {result.overall_risk_rating}")
        logger.info(f"   Suitable For: {result.suitable_for} investors")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Risk Metrics: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

async def main():
    """Run all tests"""
    logger.info("\n" + "=" * 80)
    logger.info("TESTING ALL 5 NEW CONSOLIDATED TOOLS WITH REAL DATA")
    logger.info("=" * 80 + "\n")

    results = []

    # Test each tool
    results.append(("Tool 12: Stock Screener", await test_tool_12_stock_screener()))
    results.append(("Tool 13: Ownership Analysis", await test_tool_13_ownership_analysis()))
    results.append(("Tool 14: Dividend Analysis", await test_tool_14_dividend_analysis()))
    results.append(("Tool 15: Analyst Ratings", await test_tool_15_analyst_ratings()))
    results.append(("Tool 16: Risk Metrics", await test_tool_16_risk_metrics()))

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("TEST SUMMARY")
    logger.info("=" * 80)

    for tool_name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        logger.info(f"{status} - {tool_name}")

    total_passed = sum(1 for _, success in results if success)
    total_tests = len(results)

    logger.info(f"\nTotal: {total_passed}/{total_tests} tests passed")

    if total_passed == total_tests:
        logger.info("\n🎉 ALL TESTS PASSED! All 5 new consolidated tools are working correctly.")
        return 0
    else:
        logger.error(f"\n⚠️  {total_tests - total_passed} test(s) failed.")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
    finally:
        asyncio.run(http_client.aclose())
    exit(exit_code)
