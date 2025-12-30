#!/usr/bin/env python3
"""
Owner Earnings Calculator - Warren Buffett's 1986 Formula

Owner Earnings = Net Income
                + Depreciation & Amortization
                + Other Non-Cash Charges
                - Maintenance CapEx
                - Working Capital Changes
                + Stock-Based Compensation (controversial)

Usage:
    python owner_earnings.py --net-income 1000 --depreciation 200 --capex 300
    python owner_earnings.py --help
"""

import argparse
import json


def calculate_owner_earnings(
    net_income: float,
    depreciation_amortization: float,
    other_non_cash: float = 0,
    total_capex: float = 0,
    maintenance_capex_ratio: float = 0.6,
    working_capital_change: float = 0,
    stock_based_comp: float = 0,
    currency: str = "USD"
) -> dict:
    """
    Calculate Owner Earnings using Buffett's methodology.
    
    Args:
        net_income: Reported net income
        depreciation_amortization: D&A from cash flow statement
        other_non_cash: Other non-cash charges (impairments, etc.)
        total_capex: Total capital expenditures
        maintenance_capex_ratio: Ratio of CapEx for maintenance (default 60%)
        working_capital_change: Change in working capital (positive = use of cash)
        stock_based_comp: Stock-based compensation expense
        currency: Currency symbol for display
    
    Returns:
        dict: Owner earnings calculation with components
    """
    # Calculate maintenance vs growth CapEx
    maintenance_capex = total_capex * maintenance_capex_ratio
    growth_capex = total_capex - maintenance_capex
    
    # Owner Earnings formula
    owner_earnings = (
        net_income
        + depreciation_amortization
        + other_non_cash
        - maintenance_capex
        - working_capital_change
        + stock_based_comp
    )
    
    # Quality metrics
    oe_to_net_income = (owner_earnings / net_income * 100) if net_income != 0 else 0
    capex_to_depreciation = (total_capex / depreciation_amortization) if depreciation_amortization != 0 else 0
    
    # Buffett quality assessment
    if oe_to_net_income > 120:
        quality = "EXCELLENT - Strong cash generation"
    elif oe_to_net_income > 100:
        quality = "GOOD - Owner earnings exceed reported income"
    elif oe_to_net_income > 80:
        quality = "FAIR - Some earnings quality concerns"
    else:
        quality = "POOR - Significant cash consumption"
    
    return {
        "owner_earnings": round(owner_earnings, 2),
        "currency": currency,
        "components": {
            "net_income": net_income,
            "add_depreciation_amortization": depreciation_amortization,
            "add_other_non_cash": other_non_cash,
            "subtract_maintenance_capex": -maintenance_capex,
            "subtract_working_capital_change": -working_capital_change,
            "add_stock_based_comp": stock_based_comp
        },
        "capex_analysis": {
            "total_capex": total_capex,
            "maintenance_capex": round(maintenance_capex, 2),
            "growth_capex": round(growth_capex, 2),
            "maintenance_ratio_used": maintenance_capex_ratio
        },
        "quality_metrics": {
            "oe_to_net_income_pct": round(oe_to_net_income, 1),
            "capex_to_depreciation_ratio": round(capex_to_depreciation, 2),
            "quality_assessment": quality
        },
        "buffett_insight": get_buffett_insight(oe_to_net_income, capex_to_depreciation)
    }


def calculate_maintenance_capex_greenwald(
    historical_data: list[dict]
) -> dict:
    """
    Bruce Greenwald method for maintenance CapEx estimation.
    Uses flat/declining revenue years to estimate maintenance CapEx.
    
    Args:
        historical_data: List of dicts with 'year', 'revenue', 'capex' keys
    
    Returns:
        dict: Maintenance CapEx analysis
    """
    if len(historical_data) < 3:
        return {"error": "Need at least 3 years of data"}
    
    # Sort by year
    sorted_data = sorted(historical_data, key=lambda x: x['year'])
    
    # Find flat/declining years
    flat_declining_years = []
    for i in range(1, len(sorted_data)):
        current = sorted_data[i]
        previous = sorted_data[i-1]
        
        revenue_growth = (current['revenue'] - previous['revenue']) / previous['revenue']
        
        if revenue_growth <= 0.02:  # Flat or declining (<=2% growth)
            capex_ratio = current['capex'] / current['revenue']
            flat_declining_years.append({
                'year': current['year'],
                'revenue': current['revenue'],
                'capex': current['capex'],
                'capex_ratio': capex_ratio,
                'revenue_growth': revenue_growth
            })
    
    if not flat_declining_years:
        # Use lowest CapEx/Sales ratio years
        all_ratios = [(d['year'], d['capex']/d['revenue']) for d in sorted_data]
        all_ratios.sort(key=lambda x: x[1])
        avg_ratio = sum(r[1] for r in all_ratios[:3]) / 3
        method = "Lowest ratio method (no flat years found)"
    else:
        avg_ratio = sum(y['capex_ratio'] for y in flat_declining_years) / len(flat_declining_years)
        method = "Greenwald method (flat/declining years)"
    
    return {
        "maintenance_capex_ratio": round(avg_ratio, 4),
        "maintenance_capex_pct": round(avg_ratio * 100, 2),
        "method_used": method,
        "flat_declining_years": flat_declining_years,
        "recommendation": f"Use {round(avg_ratio * 100, 1)}% of revenue as maintenance CapEx"
    }


def get_buffett_insight(oe_ratio: float, capex_ratio: float) -> str:
    """Get relevant Buffett wisdom based on metrics."""
    if oe_ratio > 120 and capex_ratio < 1.0:
        return "'The best business is one that produces high returns on capital and doesn't require continued reinvestment to maintain those returns.' - Low CapEx intensity is ideal."
    elif oe_ratio < 80:
        return "'Time is the enemy of the mediocre business.' - This company consumes more cash than it reports in earnings."
    elif capex_ratio > 1.5:
        return "'Heavy capital requirements kill returns.' - High CapEx relative to depreciation suggests capital intensity."
    else:
        return "'Owner earnings show you what you can actually take out of a business.' - Focus on cash, not accounting profits."


def main():
    parser = argparse.ArgumentParser(
        description="Calculate Owner Earnings using Warren Buffett's methodology",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Basic calculation:
    python owner_earnings.py --net-income 1000 --depreciation 200 --capex 300

  Full calculation with all inputs:
    python owner_earnings.py --net-income 1000 --depreciation 200 --capex 300 \\
        --other-non-cash 50 --working-capital 100 --stock-comp 75 --maintenance-ratio 0.65

  Output as JSON:
    python owner_earnings.py --net-income 1000 --depreciation 200 --capex 300 --json
        """
    )
    
    parser.add_argument('--net-income', type=float, required=True,
                        help='Net income (required)')
    parser.add_argument('--depreciation', type=float, required=True,
                        help='Depreciation & Amortization (required)')
    parser.add_argument('--capex', type=float, default=0,
                        help='Total capital expenditures')
    parser.add_argument('--other-non-cash', type=float, default=0,
                        help='Other non-cash charges')
    parser.add_argument('--working-capital', type=float, default=0,
                        help='Working capital change (positive = cash use)')
    parser.add_argument('--stock-comp', type=float, default=0,
                        help='Stock-based compensation')
    parser.add_argument('--maintenance-ratio', type=float, default=0.6,
                        help='Maintenance CapEx ratio (default: 0.6)')
    parser.add_argument('--currency', type=str, default='USD',
                        help='Currency for display (default: USD)')
    parser.add_argument('--json', action='store_true',
                        help='Output as JSON')
    
    args = parser.parse_args()
    
    result = calculate_owner_earnings(
        net_income=args.net_income,
        depreciation_amortization=args.depreciation,
        other_non_cash=args.other_non_cash,
        total_capex=args.capex,
        maintenance_capex_ratio=args.maintenance_ratio,
        working_capital_change=args.working_capital,
        stock_based_comp=args.stock_comp,
        currency=args.currency
    )
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("\n" + "="*60)
        print("OWNER EARNINGS CALCULATION")
        print("="*60)
        print(f"\n📊 OWNER EARNINGS: {result['currency']} {result['owner_earnings']:,.2f}")
        print(f"\n📈 Quality: {result['quality_metrics']['quality_assessment']}")
        print(f"   OE/Net Income: {result['quality_metrics']['oe_to_net_income_pct']}%")
        print(f"   CapEx/D&A: {result['quality_metrics']['capex_to_depreciation_ratio']}x")
        print(f"\n💡 {result['buffett_insight']}")
        print("\n" + "-"*60)
        print("COMPONENTS:")
        for key, value in result['components'].items():
            sign = "+" if value >= 0 else ""
            print(f"  {key.replace('_', ' ').title()}: {sign}{value:,.2f}")
        print("-"*60)
    
    return result


if __name__ == "__main__":
    main()
