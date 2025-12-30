#!/usr/bin/env python3
"""
Buffett Indicator Calculator - Market Cap / GDP Ratio

Thresholds:
- <70%: Strong buy - "shooting fish in a barrel"
- 70-80%: Buy zone - "time to get aggressive"  
- 80-100%: Fair value - "be selective"
- 100-150%: Caution - "playing with fire"
- 150-200%: Danger zone
- >200%: Extreme overvaluation

Usage:
    python buffett_indicator.py --market-cap 50 --gdp 27
"""

import argparse
import json


def calculate_buffett_indicator(
    total_market_cap: float,
    gdp: float,
    historical_average: float = 0.85
) -> dict:
    """Calculate Buffett Indicator (Total Market Cap / GDP)."""
    
    ratio = (total_market_cap / gdp) * 100
    deviation = ((ratio / 100) - historical_average) / historical_average * 100
    
    if ratio < 70:
        zone, color = "STRONG BUY", "🟢🟢🟢"
        action = "Deploy capital aggressively"
        quote = "'Be greedy when others are fearful.'"
    elif ratio < 80:
        zone, color = "BUY", "🟢🟢"
        action = "Deploy capital steadily"
        quote = "'The stock market transfers money from impatient to patient.'"
    elif ratio < 100:
        zone, color = "FAIR VALUE", "🟢"
        action = "Be selective, focus on quality"
        quote = "'Buy wonderful companies at fair prices.'"
    elif ratio < 150:
        zone, color = "CAUTION", "🟡"
        action = "Build cash, be very selective"
        quote = "'Only when tide goes out do you see who's swimming naked.'"
    elif ratio < 200:
        zone, color = "DANGER", "🟠"
        action = "High cash, trim positions"
        quote = "'Be fearful when others are greedy.'"
    else:
        zone, color = "EXTREME", "🔴"
        action = "Maximum caution"
        quote = "'Certain doom ahead... eventually.'"
    
    fair_value_cap = gdp * historical_average
    drawdown_to_fair = max(0, ((total_market_cap - fair_value_cap) / total_market_cap) * 100)
    
    return {
        "buffett_indicator": round(ratio, 1),
        "zone": zone,
        "zone_color": color,
        "market_cap_trillion": total_market_cap,
        "gdp_trillion": gdp,
        "action": action,
        "deviation_from_avg_pct": round(deviation, 1),
        "potential_drawdown_pct": round(drawdown_to_fair, 1),
        "buffett_quote": quote
    }


def main():
    parser = argparse.ArgumentParser(description="Calculate Buffett Indicator")
    parser.add_argument('--market-cap', type=float, required=True, help='Market cap (trillion)')
    parser.add_argument('--gdp', type=float, required=True, help='GDP (trillion)')
    parser.add_argument('--json', action='store_true', help='JSON output')
    
    args = parser.parse_args()
    result = calculate_buffett_indicator(args.market_cap, args.gdp)
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"\n{result['zone_color']} BUFFETT INDICATOR: {result['buffett_indicator']}%")
        print(f"Zone: {result['zone']}")
        print(f"Action: {result['action']}")
        print(f"Potential Drawdown: {result['potential_drawdown_pct']}%")
        print(f"\n💡 {result['buffett_quote']}")
    
    return result


if __name__ == "__main__":
    main()
