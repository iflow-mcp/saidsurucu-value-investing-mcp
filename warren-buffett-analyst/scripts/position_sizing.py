#!/usr/bin/env python3
"""
Position Sizing Calculator - Modified Kelly Criterion (Buffett Style)

Position Size = (Edge/Odds) × Conviction Factor × Safety Adjustment

Buffett never uses full Kelly - typically 1/4 to 1/2 Kelly.
Concentration is key: "Diversification is protection against ignorance."

Usage:
    python position_sizing.py --expected-return 0.20 --win-prob 0.85 --moat formidable
    python position_sizing.py --help
"""

import argparse
import json
from enum import Enum
from typing import Optional


class ConvictionLevel(Enum):
    EXTREME = "extreme"      # 25-50% position
    HIGH = "high"            # 10-25% position
    STANDARD = "standard"    # 5-10% position
    STARTER = "starter"      # 1-5% position


class MoatQuality(Enum):
    INEVITABLE = "inevitable"      # Will dominate 20+ years
    FORMIDABLE = "formidable"      # Extremely difficult to displace
    STRONG = "strong"              # Clear advantages
    QUESTIONABLE = "questionable"  # No durable moat


def calculate_position_size(
    expected_return: float,
    win_probability: float,
    risk_free_rate: float = 0.05,
    moat_quality: str = "strong",
    current_portfolio_value: Optional[float] = None,
    max_single_position: float = 0.50  # Berkshire sometimes goes 50%+
) -> dict:
    """
    Calculate position size using modified Kelly Criterion.
    
    Args:
        expected_return: Expected annual return (0.20 = 20%)
        win_probability: Probability thesis is correct (0.85 = 85%)
        risk_free_rate: Risk-free rate for edge calculation
        moat_quality: inevitable/formidable/strong/questionable
        current_portfolio_value: For dollar amount calculation
        max_single_position: Maximum position limit
    
    Returns:
        dict: Position sizing recommendation
    """
    # Validate inputs
    expected_return = max(0, expected_return)
    win_probability = max(0.1, min(0.99, win_probability))
    
    # Calculate edge (excess return over risk-free)
    edge = expected_return - risk_free_rate
    
    # Calculate odds (simplified variance proxy)
    # Higher win probability = lower variance = can bet more
    odds = (1 - win_probability) + 0.05  # Floor at 5%
    
    # Conviction factor based on moat quality
    conviction_factors = {
        "inevitable": 2.0,
        "formidable": 1.5,
        "strong": 1.0,
        "questionable": 0.5
    }
    conviction_factor = conviction_factors.get(moat_quality.lower(), 1.0)
    
    # Safety adjustment (Buffett uses ~1/4 to 1/2 Kelly)
    safety_adjustment = 0.35
    
    # Raw Kelly fraction
    if odds > 0:
        kelly_fraction = (edge / odds) * conviction_factor * safety_adjustment
    else:
        kelly_fraction = 0
    
    # Determine conviction level and position range
    if (expected_return > 0.30 and 
        win_probability > 0.90 and 
        moat_quality.lower() == "inevitable"):
        conviction = ConvictionLevel.EXTREME
        position_range = (0.25, 0.50)
        position_description = "Fat pitch - swing hard"
    elif expected_return > 0.20 and win_probability > 0.80:
        conviction = ConvictionLevel.HIGH
        position_range = (0.10, 0.25)
        position_description = "Strong conviction - meaningful position"
    elif expected_return > 0.15 and win_probability > 0.70:
        conviction = ConvictionLevel.STANDARD
        position_range = (0.05, 0.10)
        position_description = "Good opportunity - standard allocation"
    else:
        conviction = ConvictionLevel.STARTER
        position_range = (0.01, 0.05)
        position_description = "Building conviction - start small"
    
    # Final position (constrained to range and max)
    suggested_position = max(
        position_range[0],
        min(kelly_fraction, position_range[1], max_single_position)
    )
    
    # Build result
    result = {
        "suggested_position_pct": round(suggested_position * 100, 1),
        "position_range_pct": {
            "min": round(position_range[0] * 100, 1),
            "max": round(position_range[1] * 100, 1)
        },
        "conviction_level": conviction.value,
        "position_description": position_description,
        "kelly_analysis": {
            "raw_kelly_fraction": round(kelly_fraction, 4),
            "edge": round(edge, 4),
            "odds_proxy": round(odds, 4),
            "conviction_factor": conviction_factor,
            "safety_adjustment": safety_adjustment
        },
        "inputs": {
            "expected_return": expected_return,
            "win_probability": win_probability,
            "risk_free_rate": risk_free_rate,
            "moat_quality": moat_quality
        },
        "buffett_wisdom": get_position_wisdom(conviction, moat_quality),
        "historical_examples": get_historical_examples(conviction)
    }
    
    # Dollar amounts if portfolio value provided
    if current_portfolio_value:
        result["dollar_amounts"] = {
            "suggested_amount": round(current_portfolio_value * suggested_position, 2),
            "range_min": round(current_portfolio_value * position_range[0], 2),
            "range_max": round(current_portfolio_value * position_range[1], 2),
            "portfolio_value": current_portfolio_value
        }
    
    return result


def calculate_portfolio_construction(
    positions: list[dict]
) -> dict:
    """
    Analyze portfolio construction and concentration.
    
    Args:
        positions: List of dicts with 'name', 'position_pct', 'moat_quality'
    
    Returns:
        dict: Portfolio analysis
    """
    if not positions:
        return {"error": "No positions provided"}
    
    # Sort by position size
    sorted_positions = sorted(positions, key=lambda x: x.get('position_pct', 0), reverse=True)
    
    total_weight = sum(p.get('position_pct', 0) for p in positions)
    top_5_weight = sum(p.get('position_pct', 0) for p in sorted_positions[:5])
    top_10_weight = sum(p.get('position_pct', 0) for p in sorted_positions[:10])
    
    # Concentration assessment
    if top_5_weight > 70:
        concentration_assessment = "BUFFETT-STYLE - Highly concentrated"
        concentration_note = "Matches Buffett's typical 70-80% in top 5 positions"
    elif top_5_weight > 50:
        concentration_assessment = "FOCUSED - Moderately concentrated"
        concentration_note = "Good focus but could concentrate more in highest conviction"
    else:
        concentration_assessment = "DIVERSIFIED - Lower concentration"
        concentration_note = "More diversified than Buffett prefers"
    
    # Moat quality distribution
    moat_distribution = {}
    for p in positions:
        moat = p.get('moat_quality', 'unknown')
        if moat not in moat_distribution:
            moat_distribution[moat] = {"count": 0, "weight": 0}
        moat_distribution[moat]["count"] += 1
        moat_distribution[moat]["weight"] += p.get('position_pct', 0)
    
    return {
        "portfolio_summary": {
            "total_positions": len(positions),
            "total_weight": round(total_weight, 1),
            "top_5_weight": round(top_5_weight, 1),
            "top_10_weight": round(top_10_weight, 1),
            "cash_position": round(100 - total_weight, 1)
        },
        "concentration_assessment": concentration_assessment,
        "concentration_note": concentration_note,
        "moat_distribution": moat_distribution,
        "positions_ranked": [
            {
                "rank": i + 1,
                "name": p.get('name', 'Unknown'),
                "weight": p.get('position_pct', 0),
                "moat": p.get('moat_quality', 'unknown')
            }
            for i, p in enumerate(sorted_positions[:10])
        ],
        "buffett_rules": {
            "max_single_position": "50% (personal account), 25-40% typical",
            "top_5_target": "70-80% of portfolio",
            "cash_minimum": "5% always available",
            "correlation_limit": "Max 40% in single sector"
        }
    }


def get_position_wisdom(conviction: ConvictionLevel, moat: str) -> str:
    """Get Buffett wisdom based on conviction and moat."""
    wisdoms = {
        ConvictionLevel.EXTREME: {
            "inevitable": "'When it rains gold, put out the bucket, not the thimble.' - This is your fat pitch.",
            "default": "'The best thing that happens to us is when a great company gets into temporary trouble.' - Swing hard."
        },
        ConvictionLevel.HIGH: {
            "default": "'Diversification is protection against ignorance. It makes little sense if you know what you are doing.'"
        },
        ConvictionLevel.STANDARD: {
            "default": "'Risk comes from not knowing what you're doing.' - Standard position until conviction builds."
        },
        ConvictionLevel.STARTER: {
            "default": "'The stock market is designed to transfer money from the active to the patient.' - Wait for your pitch."
        }
    }
    
    level_wisdoms = wisdoms.get(conviction, {})
    return level_wisdoms.get(moat, level_wisdoms.get("default", ""))


def get_historical_examples(conviction: ConvictionLevel) -> list[dict]:
    """Get historical Buffett position examples."""
    examples = {
        ConvictionLevel.EXTREME: [
            {"position": "Coca-Cola 1988-1994", "weight": "43%", "result": "10x in 10 years"},
            {"position": "Apple 2016-2020", "weight": "48%", "result": "4x return"},
            {"position": "American Express 1960s", "weight": "40%", "result": "Partnership made"}
        ],
        ConvictionLevel.HIGH: [
            {"position": "Wells Fargo peak", "weight": "24%", "result": "Multi-bagger before problems"},
            {"position": "Bank of America", "weight": "15%", "result": "Ongoing position"},
            {"position": "Kraft Heinz", "weight": "13%", "result": "Mistake - learned lesson"}
        ],
        ConvictionLevel.STANDARD: [
            {"position": "Chevron", "weight": "9%", "result": "Energy diversification"},
            {"position": "Verizon", "weight": "8%", "result": "Dividend play"},
            {"position": "General Motors", "weight": "6%", "result": "Traded position"}
        ],
        ConvictionLevel.STARTER: [
            {"position": "BYD initial", "weight": "<1%", "result": "Built to multi-bagger"},
            {"position": "Pilot Flying J", "weight": "3%", "result": "Building position"}
        ]
    }
    return examples.get(conviction, [])


def main():
    parser = argparse.ArgumentParser(
        description="Calculate position size using Buffett's modified Kelly Criterion",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  High conviction position:
    python position_sizing.py --expected-return 0.25 --win-prob 0.85 --moat formidable

  Fat pitch (extreme conviction):
    python position_sizing.py --expected-return 0.35 --win-prob 0.92 --moat inevitable

  With portfolio value:
    python position_sizing.py --expected-return 0.20 --win-prob 0.80 --moat strong --portfolio 1000000

Moat quality options: inevitable, formidable, strong, questionable
        """
    )
    
    parser.add_argument('--expected-return', type=float, required=True,
                        help='Expected annual return (0.20 = 20%%)')
    parser.add_argument('--win-prob', type=float, required=True,
                        help='Probability thesis is correct (0.85 = 85%%)')
    parser.add_argument('--risk-free', type=float, default=0.05,
                        help='Risk-free rate (default: 5%%)')
    parser.add_argument('--moat', type=str, default='strong',
                        choices=['inevitable', 'formidable', 'strong', 'questionable'],
                        help='Moat quality (default: strong)')
    parser.add_argument('--portfolio', type=float, default=None,
                        help='Portfolio value for dollar amounts')
    parser.add_argument('--max-position', type=float, default=0.50,
                        help='Maximum single position (default: 50%%)')
    parser.add_argument('--json', action='store_true',
                        help='Output as JSON')
    
    args = parser.parse_args()
    
    result = calculate_position_size(
        expected_return=args.expected_return,
        win_probability=args.win_prob,
        risk_free_rate=args.risk_free,
        moat_quality=args.moat,
        current_portfolio_value=args.portfolio,
        max_single_position=args.max_position
    )
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("\n" + "="*60)
        print("POSITION SIZING RECOMMENDATION")
        print("="*60)
        print(f"\n🎯 SUGGESTED POSITION: {result['suggested_position_pct']}%")
        print(f"   Range: {result['position_range_pct']['min']}% - {result['position_range_pct']['max']}%")
        print(f"\n📊 Conviction Level: {result['conviction_level'].upper()}")
        print(f"   {result['position_description']}")
        
        if "dollar_amounts" in result:
            print(f"\n💵 Dollar Amount: ${result['dollar_amounts']['suggested_amount']:,.2f}")
            print(f"   Range: ${result['dollar_amounts']['range_min']:,.2f} - ${result['dollar_amounts']['range_max']:,.2f}")
        
        print("\n📈 Kelly Analysis:")
        print(f"   Edge: {result['kelly_analysis']['edge']:.2%}")
        print(f"   Raw Kelly: {result['kelly_analysis']['raw_kelly_fraction']:.2%}")
        print(f"   Conviction Factor: {result['kelly_analysis']['conviction_factor']}x ({args.moat} moat)")
        
        print(f"\n💡 {result['buffett_wisdom']}")
        
        print("\n📚 Historical Examples:")
        for ex in result['historical_examples'][:3]:
            print(f"   • {ex['position']}: {ex['weight']} → {ex['result']}")
        
        print("="*60)
    
    return result


if __name__ == "__main__":
    main()
