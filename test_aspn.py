#!/usr/bin/env python3
"""Test ASPN ticker with updated CompanyInfo model"""
import asyncio
from providers.yfinance_provider import YahooFinanceProvider
from models.value_investing_models import CompanyInfoSonucu
from decimal import Decimal

async def test_aspn():
    yf = YahooFinanceProvider()

    # Fetch raw company info
    data = await yf.get_company_info("ASPN", market="US")

    if data.get("error"):
        print(f"❌ Error: {data['error']}")
        return

    info = data

    # Create CompanyInfoSonucu with all fields including current_price
    result = CompanyInfoSonucu(
        ticker="ASPN",
        company_name=info.get("longName") or info.get("shortName", "ASPN"),
        sector=info.get("sector"),
        industry=info.get("industry"),
        description=info.get("longBusinessSummary"),
        market_cap=Decimal(info["marketCap"]) if "marketCap" in info and info["marketCap"] else None,
        enterprise_value=Decimal(info["enterpriseValue"]) if "enterpriseValue" in info and info["enterpriseValue"] else None,
        employees=info.get("fullTimeEmployees"),
        website=info.get("website"),
        address=info.get("address1"),
        phone=info.get("phone"),
        ceo=None,
        founded=None,
        exchange=info.get("exchange", ""),
        currency=info.get("currency", "USD"),
        shares_outstanding=Decimal(info["sharesOutstanding"]) if "sharesOutstanding" in info and info["sharesOutstanding"] else None,
        float_shares=Decimal(info["floatShares"]) if "floatShares" in info and info["floatShares"] else None,
        current_price=Decimal(info["currentPrice"]) if "currentPrice" in info and info["currentPrice"] else None,
        metadata={
            "country": info.get("country"),
            "city": info.get("city"),
            "state": info.get("state"),
            "zip": info.get("zip")
        }
    )

    print("✅ ASPN Company Info Test Results:")
    print(f"   Ticker: {result.ticker}")
    print(f"   Company: {result.company_name}")
    print(f"   Sector: {result.sector}")
    print(f"   Industry: {result.industry}")
    print(f"   Market Cap: ${result.market_cap:,.0f}" if result.market_cap else "   Market Cap: None")
    print(f"   Current Price: ${result.current_price}" if result.current_price else "   Current Price: None")
    print(f"   Employees: {result.employees:,}" if result.employees else "   Employees: None")
    print(f"   Exchange: {result.exchange}")
    print(f"   Currency: {result.currency}")
    print(f"   Shares Outstanding: {result.shares_outstanding:,.0f}" if result.shares_outstanding else "   Shares Outstanding: None")

if __name__ == "__main__":
    asyncio.run(test_aspn())
