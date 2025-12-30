#!/usr/bin/env python3
"""
Intrinsic Value Calculator - Buffett DCF Methodology

Key principles:
- Growth capped at 15% (years 1-5), 10% (years 6-10), GDP thereafter
- Discount rate minimum 10%
- Terminal multiple 15x for quality businesses
- Conservative assumptions always

Usage:
    python intrinsic_value.py --owner-earnings 1000 --growth 0.12 --discount 0.10
    python intrinsic_value.py --help
"""

import argparse
import json
from typing import Optional


def calculate_intrinsic_value(
    owner_earnings: float,
    growth_rate_y1_5: float = 0.10,
    growth_rate_y6_10: float = 0.05,
    terminal_growth: float = 0.03,
    discount_rate: float = 0.10,
    terminal_multiple: float = 15,
    shares_outstanding: Optional[float] = None,
    currency: str = "USD"
) -> dict:
    """
    Calculate intrinsic value using Buffett's DCF methodology.
    
    Args:
        owner_earnings: Starting owner earnings
        growth_rate_y1_5: Growth rate years 1-5 (capped at 15%)
        growth_rate_y6_10: Growth rate years 6-10 (capped at 10%)
        terminal_growth: Terminal growth rate (typically GDP)
        discount_rate: Required return (minimum 10%)
        terminal_multiple: Terminal value multiple (15x for quality)
        shares_outstanding: For per-share calculation
        currency: Currency symbol
    
    Returns:
        dict: Complete valuation analysis
    """
    # Apply Buffett's conservative caps
    original_growth_1_5 = growth_rate_y1_5
    original_growth_6_10 = growth_rate_y6_10
    original_discount = discount_rate
    
    growth_rate_y1_5 = min(growth_rate_y1_5, 0.15)
    growth_rate_y6_10 = min(growth_rate_y6_10, 0.10)
    discount_rate = max(discount_rate, 0.10)
    terminal_growth = min(terminal_growth, 0.04)  # Max 4% terminal
    
    # Track adjustments
    adjustments_made = []
    if original_growth_1_5 > 0.15:
        adjustments_made.append(f"Growth Y1-5 capped: {original_growth_1_5:.1%} → {growth_rate_y1_5:.1%}")
    if original_growth_6_10 > 0.10:
        adjustments_made.append(f"Growth Y6-10 capped: {original_growth_6_10:.1%} → {growth_rate_y6_10:.1%}")
    if original_discount < 0.10:
        adjustments_made.append(f"Discount rate floored: {original_discount:.1%} → {discount_rate:.1%}")
    
    # Calculate yearly cash flows
    cash_flows = []
    current_cf = owner_earnings
    
    # Years 1-5: Higher growth phase
    for year in range(1, 6):
        current_cf *= (1 + growth_rate_y1_5)
        discount_factor = (1 + discount_rate) ** year
        pv = current_cf / discount_factor
        cash_flows.append({
            "year": year,
            "phase": "Growth",
            "growth_rate": growth_rate_y1_5,
            "cash_flow": round(current_cf, 2),
            "discount_factor": round(discount_factor, 4),
            "present_value": round(pv, 2)
        })
    
    # Years 6-10: Maturing growth phase
    for year in range(6, 11):
        current_cf *= (1 + growth_rate_y6_10)
        discount_factor = (1 + discount_rate) ** year
        pv = current_cf / discount_factor
        cash_flows.append({
            "year": year,
            "phase": "Maturing",
            "growth_rate": growth_rate_y6_10,
            "cash_flow": round(current_cf, 2),
            "discount_factor": round(discount_factor, 4),
            "present_value": round(pv, 2)
        })
    
    # Terminal value calculation
    year_10_cf = current_cf
    terminal_value = year_10_cf * terminal_multiple
    terminal_discount_factor = (1 + discount_rate) ** 10
    terminal_pv = terminal_value / terminal_discount_factor
    
    # Alternative: Gordon Growth Model terminal value
    gordon_terminal = (year_10_cf * (1 + terminal_growth)) / (discount_rate - terminal_growth)
    gordon_terminal_pv = gordon_terminal / terminal_discount_factor
    
    # Sum present values
    pv_cash_flows = sum(cf["present_value"] for cf in cash_flows)
    intrinsic_value = pv_cash_flows + terminal_pv
    intrinsic_value_gordon = pv_cash_flows + gordon_terminal_pv
    
    # Valuation ranges (conservative to optimistic)
    conservative_value = intrinsic_value * 0.80  # 20% haircut
    base_value = intrinsic_value
    optimistic_value = intrinsic_value * 1.20  # 20% premium
    
    result = {
        "intrinsic_value": round(intrinsic_value, 2),
        "currency": currency,
        "valuation_range": {
            "conservative": round(conservative_value, 2),
            "base_case": round(base_value, 2),
            "optimistic": round(optimistic_value, 2)
        },
        "components": {
            "pv_of_cash_flows": round(pv_cash_flows, 2),
            "terminal_value": round(terminal_value, 2),
            "terminal_pv": round(terminal_pv, 2),
            "terminal_pct_of_value": round((terminal_pv / intrinsic_value) * 100, 1)
        },
        "alternative_terminal": {
            "gordon_growth_value": round(intrinsic_value_gordon, 2),
            "gordon_terminal": round(gordon_terminal, 2),
            "gordon_terminal_pv": round(gordon_terminal_pv, 2)
        },
        "assumptions": {
            "owner_earnings": owner_earnings,
            "growth_y1_5": growth_rate_y1_5,
            "growth_y6_10": growth_rate_y6_10,
            "terminal_growth": terminal_growth,
            "discount_rate": discount_rate,
            "terminal_multiple": terminal_multiple
        },
        "yearly_projections": cash_flows,
        "adjustments_made": adjustments_made if adjustments_made else ["None - all inputs within Buffett parameters"],
        "buffett_insight": get_valuation_insight(terminal_pv / intrinsic_value, growth_rate_y1_5)
    }
    
    # Per share calculations
    if shares_outstanding and shares_outstanding > 0:
        result["per_share"] = {
            "intrinsic_value_per_share": round(intrinsic_value / shares_outstanding, 2),
            "conservative_per_share": round(conservative_value / shares_outstanding, 2),
            "optimistic_per_share": round(optimistic_value / shares_outstanding, 2),
            "shares_outstanding": shares_outstanding
        }
    
    return result


def calculate_discount_rate(
    risk_free_rate: float,
    equity_risk_premium: float = 0.05,
    company_specific_risk: float = 0.0,
    country_risk: float = 0.0
) -> dict:
    """
    Calculate appropriate discount rate for DCF.
    
    Buffett typically uses 10% minimum regardless of rates.
    """
    calculated_rate = risk_free_rate + equity_risk_premium + company_specific_risk + country_risk
    buffett_rate = max(calculated_rate, 0.10)
    
    return {
        "calculated_rate": round(calculated_rate, 4),
        "buffett_adjusted_rate": round(buffett_rate, 4),
        "components": {
            "risk_free_rate": risk_free_rate,
            "equity_risk_premium": equity_risk_premium,
            "company_specific_risk": company_specific_risk,
            "country_risk": country_risk
        },
        "note": "Buffett uses 10% minimum regardless of current interest rates" if buffett_rate > calculated_rate else "Rate meets Buffett minimum"
    }


def get_valuation_insight(terminal_pct: float, growth_rate: float) -> str:
    """Get Buffett wisdom based on valuation characteristics."""
    if terminal_pct > 0.70:
        return "'Be wary of projections that require the terminal value to do all the heavy lifting.' - High terminal value dependency adds risk."
    elif growth_rate > 0.12:
        return "'Growth is always a component of value, but it can be negative.' - High growth assumptions require high conviction in moat durability."
    else:
        return "'I'd rather be approximately right than precisely wrong.' - Conservative assumptions protect against forecast errors."


def sensitivity_analysis(
    owner_earnings: float,
    growth_rates: list[float],
    discount_rates: list[float],
    terminal_multiple: float = 15
) -> dict:
    """
    Generate sensitivity table for growth vs discount rate.
    """
    results = []
    
    for growth in growth_rates:
        row = {"growth_rate": growth, "values": {}}
        for discount in discount_rates:
            value = calculate_intrinsic_value(
                owner_earnings=owner_earnings,
                growth_rate_y1_5=growth,
                growth_rate_y6_10=growth * 0.6,  # Decay to 60%
                discount_rate=discount,
                terminal_multiple=terminal_multiple
            )
            row["values"][f"{discount:.0%}"] = value["intrinsic_value"]
        results.append(row)
    
    return {
        "sensitivity_table": results,
        "parameters": {
            "owner_earnings": owner_earnings,
            "growth_rates_tested": growth_rates,
            "discount_rates_tested": discount_rates,
            "terminal_multiple": terminal_multiple
        }
    }


def main():
    parser = argparse.ArgumentParser(
        description="Calculate Intrinsic Value using Buffett's DCF methodology",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Basic valuation:
    python intrinsic_value.py --owner-earnings 1000

  Full valuation with custom assumptions:
    python intrinsic_value.py --owner-earnings 1000 --growth-1-5 0.12 --growth-6-10 0.08 \\
        --discount 0.10 --terminal-multiple 15 --shares 100

  Sensitivity analysis:
    python intrinsic_value.py --owner-earnings 1000 --sensitivity
        """
    )
    
    parser.add_argument('--owner-earnings', type=float, required=True,
                        help='Starting owner earnings (required)')
    parser.add_argument('--growth-1-5', type=float, default=0.10,
                        help='Growth rate years 1-5 (default: 10%%, max: 15%%)')
    parser.add_argument('--growth-6-10', type=float, default=0.05,
                        help='Growth rate years 6-10 (default: 5%%, max: 10%%)')
    parser.add_argument('--terminal-growth', type=float, default=0.03,
                        help='Terminal growth rate (default: 3%%)')
    parser.add_argument('--discount', type=float, default=0.10,
                        help='Discount rate (default: 10%%, min: 10%%)')
    parser.add_argument('--terminal-multiple', type=float, default=15,
                        help='Terminal value multiple (default: 15x)')
    parser.add_argument('--shares', type=float, default=None,
                        help='Shares outstanding for per-share value')
    parser.add_argument('--currency', type=str, default='USD',
                        help='Currency for display (default: USD)')
    parser.add_argument('--sensitivity', action='store_true',
                        help='Run sensitivity analysis')
    parser.add_argument('--json', action='store_true',
                        help='Output as JSON')
    
    args = parser.parse_args()
    
    if args.sensitivity:
        result = sensitivity_analysis(
            owner_earnings=args.owner_earnings,
            growth_rates=[0.05, 0.08, 0.10, 0.12, 0.15],
            discount_rates=[0.08, 0.10, 0.12, 0.15]
        )
        print(json.dumps(result, indent=2))
        return result
    
    result = calculate_intrinsic_value(
        owner_earnings=args.owner_earnings,
        growth_rate_y1_5=args.growth_1_5,
        growth_rate_y6_10=args.growth_6_10,
        terminal_growth=args.terminal_growth,
        discount_rate=args.discount,
        terminal_multiple=args.terminal_multiple,
        shares_outstanding=args.shares,
        currency=args.currency
    )
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("\n" + "="*60)
        print("INTRINSIC VALUE CALCULATION")
        print("="*60)
        print(f"\n💰 INTRINSIC VALUE: {result['currency']} {result['intrinsic_value']:,.2f}")
        print("\n📊 Valuation Range:")
        print(f"   Conservative: {result['currency']} {result['valuation_range']['conservative']:,.2f}")
        print(f"   Base Case:    {result['currency']} {result['valuation_range']['base_case']:,.2f}")
        print(f"   Optimistic:   {result['currency']} {result['valuation_range']['optimistic']:,.2f}")
        
        if "per_share" in result:
            print(f"\n📈 Per Share Value: {result['currency']} {result['per_share']['intrinsic_value_per_share']:,.2f}")
        
        print("\n📋 Value Components:")
        print(f"   PV of Cash Flows: {result['currency']} {result['components']['pv_of_cash_flows']:,.2f}")
        print(f"   Terminal PV:      {result['currency']} {result['components']['terminal_pv']:,.2f}")
        print(f"   Terminal % of Value: {result['components']['terminal_pct_of_value']}%")
        
        if result['adjustments_made'][0] != "None - all inputs within Buffett parameters":
            print("\n⚠️  Adjustments Made:")
            for adj in result['adjustments_made']:
                print(f"   • {adj}")
        
        print(f"\n💡 {result['buffett_insight']}")
        print("="*60)
    
    return result


if __name__ == "__main__":
    main()
