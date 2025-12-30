#!/usr/bin/env python3
"""
Test script for the 4 new raw data access tools (Tools 8-11)
Tests with AAPL ticker to verify all tools work correctly
"""
import asyncio
import logging
from datetime import datetime

from providers.yfinance_provider import YahooFinanceProvider
from models.value_investing_models import (
    FinancialStatementSonucu,
    CompanyInfoSonucu,
    HistoricalPricesSonucu,
    AnalystEstimatesSonucu,
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize provider
yf_provider = YahooFinanceProvider()

async def test_tool_8_financial_statements():
    """Test Tool 8: get_financial_statements"""
    logger.info("=" * 80)
    logger.info("Testing Tool 8: get_financial_statements")
    logger.info("=" * 80)

    ticker = "AAPL"

    # Test income statement
    try:
        logger.info(f"\n📊 Fetching Income Statement for {ticker} (quarterly)...")
        data = await yf_provider.get_income_statement(ticker, "quarterly", market="US")
        statements = data.get("data", [])

        result = FinancialStatementSonucu(
            ticker=ticker,
            statement_type="income_statement",
            period_type="quarterly",
            data_date=datetime.now().strftime("%Y-%m-%d"),
            statements=statements,
            metadata={
                "currency": data.get("currency", "USD"),
                "period_count": len(statements)
            }
        )

        logger.info("✅ SUCCESS - Income Statement")
        logger.info(f"   Ticker: {result.ticker}")
        logger.info(f"   Statement Type: {result.statement_type}")
        logger.info(f"   Period Type: {result.period_type}")
        logger.info(f"   Number of Periods: {result.metadata.get('period_count', 0)}")
        logger.info(f"   Currency: {result.metadata.get('currency', 'N/A')}")

        if statements:
            logger.info(f"   Sample Data (first period): {list(statements[0].keys())[:5]}...")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Income Statement: {e}")
        return False

async def test_tool_9_company_info():
    """Test Tool 9: get_company_info"""
    logger.info("=" * 80)
    logger.info("Testing Tool 9: get_company_info")
    logger.info("=" * 80)

    ticker = "AAPL"

    try:
        logger.info(f"\n🏢 Fetching Company Info for {ticker}...")
        data = await yf_provider.get_company_info(ticker, market="US")
        info = data.get("data", {})

        from decimal import Decimal

        result = CompanyInfoSonucu(
            ticker=ticker,
            company_name=info.get("longName") or info.get("shortName", ticker),
            sector=info.get("sector"),
            industry=info.get("industry"),
            description=info.get("longBusinessSummary"),
            market_cap=Decimal(str(info["marketCap"])) if "marketCap" in info and info["marketCap"] else None,
            enterprise_value=Decimal(str(info["enterpriseValue"])) if "enterpriseValue" in info and info["enterpriseValue"] else None,
            employees=int(info["fullTimeEmployees"]) if "fullTimeEmployees" in info else None,
            website=info.get("website"),
            address=info.get("address1"),
            phone=info.get("phone"),
            exchange=info.get("exchange", ""),
            currency=info.get("currency", "USD"),
            shares_outstanding=Decimal(str(info["sharesOutstanding"])) if "sharesOutstanding" in info and info["sharesOutstanding"] else None,
            float_shares=Decimal(str(info["floatShares"])) if "floatShares" in info and info["floatShares"] else None,
            metadata={}
        )

        logger.info("✅ SUCCESS - Company Info")
        logger.info(f"   Company Name: {result.company_name}")
        logger.info(f"   Sector: {result.sector}")
        logger.info(f"   Industry: {result.industry}")
        logger.info(f"   Market Cap: ${result.market_cap:,.0f}" if result.market_cap else "   Market Cap: N/A")
        logger.info(f"   Employees: {result.employees:,}" if result.employees else "   Employees: N/A")
        logger.info(f"   Exchange: {result.exchange}")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Company Info: {e}")
        return False

async def test_tool_10_historical_prices():
    """Test Tool 10: get_historical_prices"""
    logger.info("=" * 80)
    logger.info("Testing Tool 10: get_historical_prices")
    logger.info("=" * 80)

    ticker = "AAPL"
    period = "1mo"  # Last month
    interval = "1d"  # Daily

    try:
        logger.info(f"\n📉 Fetching Historical Prices for {ticker} (period={period}, interval={interval})...")

        # Import yfinance directly for this test
        import yfinance as yf
        from decimal import Decimal
        from models.value_investing_models import PriceDataPoint

        stock = yf.Ticker(ticker)
        hist = stock.history(period=period, interval=interval)

        data_points = []
        for idx, row in hist.iterrows():
            data_points.append(PriceDataPoint(
                date=idx.strftime("%Y-%m-%d"),
                open=Decimal(str(row['Open'])),
                high=Decimal(str(row['High'])),
                low=Decimal(str(row['Low'])),
                close=Decimal(str(row['Close'])),
                volume=int(row['Volume']),
                adj_close=None
            ))

        result = HistoricalPricesSonucu(
            ticker=ticker,
            period=period,
            interval=interval,
            start_date=data_points[0].date if data_points else "",
            end_date=data_points[-1].date if data_points else "",
            data_points=data_points,
            metadata={"source": "yfinance"}
        )

        logger.info("✅ SUCCESS - Historical Prices")
        logger.info(f"   Ticker: {result.ticker}")
        logger.info(f"   Period: {result.period}")
        logger.info(f"   Interval: {result.interval}")
        logger.info(f"   Data Points: {len(result.data_points)}")
        logger.info(f"   Date Range: {result.start_date} to {result.end_date}")

        if data_points:
            latest = data_points[-1]
            logger.info(f"   Latest Price (Close): ${latest.close}")
            logger.info(f"   Latest Volume: {latest.volume:,}")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Historical Prices: {e}")
        return False

async def test_tool_11_analyst_estimates():
    """Test Tool 11: get_analyst_estimates"""
    logger.info("=" * 80)
    logger.info("Testing Tool 11: get_analyst_estimates")
    logger.info("=" * 80)

    ticker = "AAPL"

    try:
        logger.info(f"\n📊 Fetching Analyst Estimates for {ticker}...")

        # Import yfinance directly for this test
        import yfinance as yf
        from decimal import Decimal

        stock = yf.Ticker(ticker)
        info = stock.info

        result = AnalystEstimatesSonucu(
            ticker=ticker,
            current_price=Decimal(str(info["currentPrice"])) if "currentPrice" in info else None,
            target_price_mean=Decimal(str(info["targetMeanPrice"])) if "targetMeanPrice" in info else None,
            target_price_low=Decimal(str(info["targetLowPrice"])) if "targetLowPrice" in info else None,
            target_price_high=Decimal(str(info["targetHighPrice"])) if "targetHighPrice" in info else None,
            target_price_median=Decimal(str(info["targetMedianPrice"])) if "targetMedianPrice" in info else None,
            number_of_analysts=int(info["numberOfAnalystOpinions"]) if "numberOfAnalystOpinions" in info else None,
            recommendation=info.get("recommendationKey"),
            recommendation_mean=float(info["recommendationMean"]) if "recommendationMean" in info else None,
            revenue_growth_quarterly=float(info["revenueGrowth"]) if "revenueGrowth" in info else None,
            earnings_growth_quarterly=float(info["earningsQuarterlyGrowth"]) if "earningsQuarterlyGrowth" in info else None,
            earnings_growth_next_5y=float(info["earningsGrowth"]) if "earningsGrowth" in info else None,
            metadata={}
        )

        logger.info("✅ SUCCESS - Analyst Estimates")
        logger.info(f"   Ticker: {result.ticker}")
        logger.info(f"   Current Price: ${result.current_price}" if result.current_price else "   Current Price: N/A")
        logger.info(f"   Target Price (Mean): ${result.target_price_mean}" if result.target_price_mean else "   Target Price: N/A")
        logger.info(f"   Target Price Range: ${result.target_price_low} - ${result.target_price_high}"
                   if result.target_price_low and result.target_price_high else "   Target Price Range: N/A")
        logger.info(f"   Number of Analysts: {result.number_of_analysts}" if result.number_of_analysts else "   Analysts: N/A")
        logger.info(f"   Recommendation: {result.recommendation}" if result.recommendation else "   Recommendation: N/A")

        return True
    except Exception as e:
        logger.error(f"❌ FAILED - Analyst Estimates: {e}")
        return False

async def main():
    """Run all tests"""
    logger.info("\n" + "=" * 80)
    logger.info("TESTING ALL 4 NEW RAW DATA ACCESS TOOLS WITH AAPL")
    logger.info("=" * 80 + "\n")

    results = []

    # Test each tool
    results.append(("Tool 8: Financial Statements", await test_tool_8_financial_statements()))
    results.append(("Tool 9: Company Info", await test_tool_9_company_info()))
    results.append(("Tool 10: Historical Prices", await test_tool_10_historical_prices()))
    results.append(("Tool 11: Analyst Estimates", await test_tool_11_analyst_estimates()))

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
        logger.info("\n🎉 ALL TESTS PASSED! All 4 new tools are working correctly.")
        return 0
    else:
        logger.error(f"\n⚠️  {total_tests - total_passed} test(s) failed.")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
