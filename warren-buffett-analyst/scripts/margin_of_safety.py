#!/usr/bin/env python3
"""
Margin of Safety Calculator - Buffett's Core Risk Management

"Rule No. 1: Never lose money. Rule No. 2: Never forget rule No. 1."

Margin of Safety = (Intrinsic Value - Price) / Intrinsic Value

Thresholds:
- 50%+: Excellent - rare buying opportunity
- 30-50%: Good - attractive entry point
- 15-30%: Fair - consider if moat is exceptional
- 0-15%: Minimal - wait for better price
- <0%: Overvalued - avoid

Usage:
    python margin_of_safety.py --intrinsic 100 --price 70
    python margin_of_safety.py --help
"""

import argparse
import json
from typing import Optional


def calculate_margin_of_safety(
    intrinsic_value: float,
    current_price: float,
    shares_outstanding: Optional[float] = None,
    currency: str = "USD"
) -> dict:
    """
    Calculate margin of safety and investment recommendation.
    
    Args:
        intrinsic_value: Calculated intrinsic value (total or per share)
        current_price: Current market price (total or per share)
        shares_outstanding: For total value calculations
        currency: Currency symbol
    
    Returns:
        dict: Margin of safety analysis
    """
    if intrinsic_value <= 0:
        return {"error": "Intrinsic value must be positive"}
    
    # Core calculations
    margin_of_safety = (intrinsic_value - current_price) / intrinsic_value
    upside_potential = (intrinsic_value - current_price) / current_price if current_price > 0 else float('inf')
    _premium_discount = -margin_of_safety  # Negative = discount, Positive = premium (for future use)
    
    # Determine assessment and recommendation
    if margin_of_safety >= 0.50:
        assessment = "EXCELLENT"
        recommendation = "STRONG BUY - Rare opportunity"
        risk_level = "LOW"
        action = "Deploy significant capital"
        buffett_quote = "'Price is what you pay, value is what you get.' - This is a fat pitch."
        emoji = "🟢🟢🟢"
    elif margin_of_safety >= 0.30:
        assessment = "GOOD"
        recommendation = "BUY - Attractive entry point"
        risk_level = "LOW-MODERATE"
        action = "Build position"
        buffett_quote = "'Be greedy when others are fearful.' - Market is giving you a gift."
        emoji = "🟢🟢"
    elif margin_of_safety >= 0.15:
        assessment = "FAIR"
        recommendation = "CONSIDER - Only if moat is exceptional"
        risk_level = "MODERATE"
        action = "Start small position or wait"
        buffett_quote = "'It's far better to buy a wonderful company at a fair price.' - Quality matters more here."
        emoji = "🟡"
    elif margin_of_safety >= 0:
        assessment = "MINIMAL"
        recommendation = "WAIT - Need better price or exceptional quality"
        risk_level = "MODERATE-HIGH"
        action = "Add to watch list"
        buffett_quote = "'Rule No. 1: Never lose money.' - Not enough cushion."
        emoji = "🟠"
    else:
        assessment = "OVERVALUED"
        recommendation = "AVOID - Price exceeds intrinsic value"
        risk_level = "HIGH"
        action = "Do not buy, consider selling if owned"
        buffett_quote = "'Be fearful when others are greedy.' - Market is too optimistic."
        emoji = "🔴"
    
    # Price targets
    price_targets = {
        "fair_value": round(intrinsic_value, 2),
        "buy_price_30_mos": round(intrinsic_value * 0.70, 2),  # 30% margin
        "strong_buy_50_mos": round(intrinsic_value * 0.50, 2),  # 50% margin
        "max_buy_price_15_mos": round(intrinsic_value * 0.85, 2)  # 15% minimum margin
    }
    
    # How much would price need to drop/rise
    if current_price > intrinsic_value:
        price_to_fair = ((current_price - intrinsic_value) / current_price) * -100
        price_to_30_mos = ((current_price - price_targets["buy_price_30_mos"]) / current_price) * -100
    else:
        price_to_fair = ((intrinsic_value - current_price) / current_price) * 100
        price_to_30_mos = ((price_targets["buy_price_30_mos"] - current_price) / current_price) * 100 if current_price < price_targets["buy_price_30_mos"] else 0
    
    result = {
        "margin_of_safety_pct": round(margin_of_safety * 100, 1),
        "upside_potential_pct": round(upside_potential * 100, 1),
        "currency": currency,
        "values": {
            "intrinsic_value": intrinsic_value,
            "current_price": current_price,
            "dollar_upside": round(intrinsic_value - current_price, 2)
        },
        "assessment": {
            "rating": assessment,
            "indicator": emoji,
            "recommendation": recommendation,
            "risk_level": risk_level,
            "action": action
        },
        "price_targets": price_targets,
        "price_movement_needed": {
            "to_fair_value_pct": round(price_to_fair, 1),
            "to_30_pct_margin_pct": round(price_to_30_mos, 1)
        },
        "buffett_quote": buffett_quote
    }
    
    # Add total values if shares provided
    if shares_outstanding and shares_outstanding > 0:
        result["total_values"] = {
            "total_intrinsic_value": round(intrinsic_value * shares_outstanding, 2),
            "total_market_cap": round(current_price * shares_outstanding, 2),
            "total_upside": round((intrinsic_value - current_price) * shares_outstanding, 2),
            "shares_outstanding": shares_outstanding
        }
    
    return result


def compare_scenarios(
    base_intrinsic: float,
    current_price: float,
    scenarios: dict[str, float],
    currency: str = "USD"
) -> dict:
    """
    Compare margin of safety across different valuation scenarios.
    
    Args:
        base_intrinsic: Base case intrinsic value
        current_price: Current market price
        scenarios: Dict of scenario names to intrinsic values
                  e.g., {"conservative": 80, "base": 100, "optimistic": 120}
        currency: Currency symbol
    """
    results = []
    
    for scenario_name, intrinsic in scenarios.items():
        mos = calculate_margin_of_safety(intrinsic, current_price, currency=currency)
        results.append({
            "scenario": scenario_name,
            "intrinsic_value": intrinsic,
            "margin_of_safety_pct": mos["margin_of_safety_pct"],
            "assessment": mos["assessment"]["rating"],
            "upside_pct": mos["upside_potential_pct"]
        })
    
    # Weighted average (assume equal weights if not specified)
    avg_mos = sum(r["margin_of_safety_pct"] for r in results) / len(results)
    
    return {
        "current_price": current_price,
        "currency": currency,
        "scenario_analysis": results,
        "average_margin_of_safety": round(avg_mos, 1),
        "recommendation": get_scenario_recommendation(results),
        "buffett_insight": "'I'd rather be approximately right than precisely wrong.' - Consider all scenarios before acting."
    }


def get_scenario_recommendation(scenarios: list[dict]) -> str:
    """Generate recommendation based on scenario analysis."""
    positive_scenarios = sum(1 for s in scenarios if s["margin_of_safety_pct"] > 0)
    strong_scenarios = sum(1 for s in scenarios if s["margin_of_safety_pct"] >= 30)
    
    if strong_scenarios == len(scenarios):
        return "STRONG BUY - Attractive in all scenarios"
    elif positive_scenarios == len(scenarios):
        return "BUY - Margin of safety in all scenarios"
    elif positive_scenarios > len(scenarios) / 2:
        return "CAUTIOUS BUY - Favorable in most scenarios"
    elif positive_scenarios > 0:
        return "HOLD/WAIT - Mixed scenario outcomes"
    else:
        return "AVOID - Overvalued in all scenarios"


def reverse_engineer_price(
    intrinsic_value: float,
    target_margin: float = 0.30,
    currency: str = "USD"
) -> dict:
    """
    Calculate target buy price for desired margin of safety.
    
    Args:
        intrinsic_value: Calculated intrinsic value
        target_margin: Desired margin of safety (0.30 = 30%)
        currency: Currency symbol
    """
    target_price = intrinsic_value * (1 - target_margin)
    
    return {
        "intrinsic_value": intrinsic_value,
        "target_margin_pct": round(target_margin * 100, 1),
        "target_buy_price": round(target_price, 2),
        "currency": currency,
        "price_levels": {
            "50_pct_margin": round(intrinsic_value * 0.50, 2),
            "40_pct_margin": round(intrinsic_value * 0.60, 2),
            "30_pct_margin": round(intrinsic_value * 0.70, 2),
            "20_pct_margin": round(intrinsic_value * 0.80, 2),
            "15_pct_margin": round(intrinsic_value * 0.85, 2),
            "fair_value": round(intrinsic_value, 2)
        },
        "buffett_note": "Set limit orders at your target price and wait. The market will eventually give you your pitch."
    }


def main():
    parser = argparse.ArgumentParser(
        description="Calculate Margin of Safety using Buffett's framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Basic calculation:
    python margin_of_safety.py --intrinsic 100 --price 70

  With shares for total values:
    python margin_of_safety.py --intrinsic 50 --price 35 --shares 1000000

  Calculate target buy price:
    python margin_of_safety.py --intrinsic 100 --target-margin 0.30

  Scenario comparison:
    python margin_of_safety.py --intrinsic 100 --price 75 --scenarios
        """
    )
    
    parser.add_argument('--intrinsic', type=float, required=True,
                        help='Intrinsic value (per share or total)')
    parser.add_argument('--price', type=float, default=None,
                        help='Current price (per share or total)')
    parser.add_argument('--shares', type=float, default=None,
                        help='Shares outstanding for total value calc')
    parser.add_argument('--currency', type=str, default='USD',
                        help='Currency symbol (default: USD)')
    parser.add_argument('--target-margin', type=float, default=None,
                        help='Calculate target price for this margin (e.g., 0.30)')
    parser.add_argument('--scenarios', action='store_true',
                        help='Run scenario analysis (conservative/base/optimistic)')
    parser.add_argument('--json', action='store_true',
                        help='Output as JSON')
    
    args = parser.parse_args()
    
    # Target price calculation mode
    if args.target_margin is not None:
        result = reverse_engineer_price(
            intrinsic_value=args.intrinsic,
            target_margin=args.target_margin,
            currency=args.currency
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("\n" + "="*60)
            print("TARGET BUY PRICE CALCULATION")
            print("="*60)
            print(f"\n📊 Intrinsic Value: {result['currency']} {result['intrinsic_value']:,.2f}")
            print(f"🎯 Target Margin: {result['target_margin_pct']}%")
            print(f"💰 TARGET BUY PRICE: {result['currency']} {result['target_buy_price']:,.2f}")
            print("\n📈 Price Levels by Margin of Safety:")
            for level, price in result['price_levels'].items():
                print(f"   {level.replace('_', ' ').title()}: {result['currency']} {price:,.2f}")
            print(f"\n💡 {result['buffett_note']}")
            print("="*60)
        return result
    
    # Scenario analysis mode
    if args.scenarios and args.price:
        scenarios = {
            "conservative": args.intrinsic * 0.80,
            "base_case": args.intrinsic,
            "optimistic": args.intrinsic * 1.20
        }
        result = compare_scenarios(
            base_intrinsic=args.intrinsic,
            current_price=args.price,
            scenarios=scenarios,
            currency=args.currency
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("\n" + "="*60)
            print("SCENARIO ANALYSIS")
            print("="*60)
            print(f"\nCurrent Price: {result['currency']} {result['current_price']:,.2f}")
            print(f"\n{'Scenario':<15} {'Intrinsic':<12} {'MoS %':<10} {'Assessment':<12}")
            print("-"*50)
            for s in result['scenario_analysis']:
                print(f"{s['scenario']:<15} {result['currency']}{s['intrinsic_value']:<11,.2f} {s['margin_of_safety_pct']:<10.1f} {s['assessment']:<12}")
            print("-"*50)
            print(f"\nAverage Margin of Safety: {result['average_margin_of_safety']}%")
            print(f"📊 {result['recommendation']}")
            print(f"\n💡 {result['buffett_insight']}")
            print("="*60)
        return result
    
    # Standard margin of safety calculation
    if args.price is None:
        print("Error: --price is required for margin of safety calculation")
        return
    
    result = calculate_margin_of_safety(
        intrinsic_value=args.intrinsic,
        current_price=args.price,
        shares_outstanding=args.shares,
        currency=args.currency
    )
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("\n" + "="*60)
        print("MARGIN OF SAFETY ANALYSIS")
        print("="*60)
        
        print(f"\n{result['assessment']['indicator']} MARGIN OF SAFETY: {result['margin_of_safety_pct']}%")
        print(f"   Assessment: {result['assessment']['rating']}")
        
        print("\n💰 Values:")
        print(f"   Intrinsic Value: {result['currency']} {result['values']['intrinsic_value']:,.2f}")
        print(f"   Current Price:   {result['currency']} {result['values']['current_price']:,.2f}")
        print(f"   Dollar Upside:   {result['currency']} {result['values']['dollar_upside']:,.2f}")
        print(f"   Upside Potential: {result['upside_potential_pct']}%")
        
        print(f"\n🎯 Recommendation: {result['assessment']['recommendation']}")
        print(f"   Risk Level: {result['assessment']['risk_level']}")
        print(f"   Action: {result['assessment']['action']}")
        
        print("\n📊 Price Targets:")
        for target, price in result['price_targets'].items():
            print(f"   {target.replace('_', ' ').title()}: {result['currency']} {price:,.2f}")
        
        if "total_values" in result:
            print("\n📈 Total Values:")
            print(f"   Market Cap:     {result['currency']} {result['total_values']['total_market_cap']:,.2f}")
            print(f"   Intrinsic Cap:  {result['currency']} {result['total_values']['total_intrinsic_value']:,.2f}")
            print(f"   Total Upside:   {result['currency']} {result['total_values']['total_upside']:,.2f}")
        
        print(f"\n💡 {result['buffett_quote']}")
        print("="*60)
    
    return result


if __name__ == "__main__":
    main()
