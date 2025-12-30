#!/usr/bin/env python3
"""
Moat (Competitive Advantage) Scoring System - Buffett Framework

Evaluates 10 key moat factors to determine competitive advantage durability.
Level 1 (Inevitable): 85%+ score - 40-50% position potential
Level 2 (Formidable): 70-84% - 20-40% position potential  
Level 3 (Strong): 55-69% - 10-20% position potential
Level 4 (Questionable): <55% - Watch list only

Usage:
    python moat_scorer.py --interactive
    python moat_scorer.py --pricing 8 --switching 7 --brand 9 --network 6 ...
"""

import argparse
import json
from dataclasses import dataclass


@dataclass
class MoatFactor:
    name: str
    score: int
    weight: float
    description: str


MOAT_FACTORS = {
    "pricing_power": {
        "description": "Ability to raise prices above inflation without losing customers",
        "weight": 1.5,  # Most important to Buffett
        "examples": {
            "10": "Coca-Cola, See's Candies - raises prices 5%+ annually",
            "7-9": "Apple - premium pricing power in ecosystem",
            "4-6": "Retailers - some pricing power in niches",
            "1-3": "Airlines, commodities - price takers"
        }
    },
    "switching_costs": {
        "description": "Cost/pain for customers to switch to competitors",
        "weight": 1.3,
        "examples": {
            "10": "Enterprise software (SAP, Oracle) - years to switch",
            "7-9": "Apple ecosystem - $10K+ family switching cost",
            "4-6": "Banks - moderate hassle to switch",
            "1-3": "Retailers - easy to switch"
        }
    },
    "network_effects": {
        "description": "Product/service improves as more people use it",
        "weight": 1.3,
        "examples": {
            "10": "Visa/Mastercard - merchant + cardholder network",
            "7-9": "Facebook/marketplaces - strong network effects",
            "4-6": "LinkedIn - professional network",
            "1-3": "Most products - no network effects"
        }
    },
    "cost_advantage": {
        "description": "Structural cost advantage over competitors",
        "weight": 1.2,
        "examples": {
            "10": "GEICO - direct model 15%+ cost advantage",
            "7-9": "Costco - scale + efficiency",
            "4-6": "Regional advantages only",
            "1-3": "No meaningful cost advantage"
        }
    },
    "brand_strength": {
        "description": "Brand recognition and trust driving purchase decisions",
        "weight": 1.2,
        "examples": {
            "10": "Coca-Cola - 100+ years of brand building",
            "7-9": "Apple, Nike - premium brand loyalty",
            "4-6": "Regional brands with loyalty",
            "1-3": "No brand differentiation"
        }
    },
    "scale_economies": {
        "description": "Cost advantages from scale that competitors can't match",
        "weight": 1.0,
        "examples": {
            "10": "Amazon/Walmart - logistics scale impossible to replicate",
            "7-9": "Large insurers - underwriting data advantage",
            "4-6": "Regional scale advantages",
            "1-3": "Scale doesn't matter or easily matched"
        }
    },
    "regulatory_moat": {
        "description": "Government regulations creating barriers to entry",
        "weight": 1.0,
        "examples": {
            "10": "Moody's/S&P - NRSRO designation required",
            "7-9": "Banks - charter requirements",
            "4-6": "Licensed professions",
            "1-3": "No regulatory protection"
        }
    },
    "customer_retention": {
        "description": "Percentage of customers that stay year over year",
        "weight": 1.0,
        "examples": {
            "10": "95%+ retention - subscription businesses",
            "7-9": "90-95% retention",
            "4-6": "80-90% retention",
            "1-3": "<80% retention - high churn"
        }
    },
    "market_share_trend": {
        "description": "Direction of market share over past 5-10 years",
        "weight": 0.8,
        "examples": {
            "10": "Consistently gaining share - dominant trajectory",
            "7-9": "Stable dominant position",
            "4-6": "Stable but not dominant",
            "1-3": "Losing share to competitors"
        }
    },
    "competitor_threat": {
        "description": "How difficult for new/existing competitors to take share (10 = low threat)",
        "weight": 0.8,
        "examples": {
            "10": "Coca-Cola - $100B couldn't displace",
            "7-9": "High barriers, few serious threats",
            "4-6": "Moderate competition",
            "1-3": "Intense competition, easy entry"
        }
    }
}


def score_moat(
    pricing_power: int = 5,
    switching_costs: int = 5,
    network_effects: int = 5,
    cost_advantage: int = 5,
    brand_strength: int = 5,
    scale_economies: int = 5,
    regulatory_moat: int = 5,
    customer_retention: int = 5,
    market_share_trend: int = 5,
    competitor_threat: int = 5,
    company_name: str = "Company"
) -> dict:
    """
    Score a company's moat using Buffett's framework.
    
    All scores are 1-10:
    1-3: Weak/None
    4-6: Moderate
    7-9: Strong
    10: Exceptional
    
    Returns:
        dict: Complete moat analysis
    """
    # Validate scores
    scores = {
        "pricing_power": max(1, min(10, pricing_power)),
        "switching_costs": max(1, min(10, switching_costs)),
        "network_effects": max(1, min(10, network_effects)),
        "cost_advantage": max(1, min(10, cost_advantage)),
        "brand_strength": max(1, min(10, brand_strength)),
        "scale_economies": max(1, min(10, scale_economies)),
        "regulatory_moat": max(1, min(10, regulatory_moat)),
        "customer_retention": max(1, min(10, customer_retention)),
        "market_share_trend": max(1, min(10, market_share_trend)),
        "competitor_threat": max(1, min(10, competitor_threat))
    }
    
    # Calculate weighted score
    total_weighted = 0
    max_weighted = 0
    
    for factor, score in scores.items():
        weight = MOAT_FACTORS[factor]["weight"]
        total_weighted += score * weight
        max_weighted += 10 * weight
    
    moat_percentage = (total_weighted / max_weighted) * 100
    
    # Determine moat level
    if moat_percentage >= 85:
        moat_level = "INEVITABLE"
        level_description = "Will dominate in 20+ years"
        position_potential = "40-50% position potential"
        investment_stance = "BUY AGGRESSIVELY at fair price"
        comparable_companies = ["Coca-Cola", "Visa", "Moody's", "Mastercard"]
        buffett_quote = "'If you gave me $100 billion and said take away the leadership, I'd give it back and say it can't be done.'"
    elif moat_percentage >= 70:
        moat_level = "FORMIDABLE"
        level_description = "Extremely difficult to displace"
        position_potential = "20-40% position potential"
        investment_stance = "BUY at reasonable price"
        comparable_companies = ["American Express", "Apple", "Bank of America"]
        buffett_quote = "'Time is the friend of the wonderful business, the enemy of the mediocre.'"
    elif moat_percentage >= 55:
        moat_level = "STRONG"
        level_description = "Clear advantages but disruption possible"
        position_potential = "10-20% position potential"
        investment_stance = "CONSIDER at attractive price"
        comparable_companies = ["Burlington Northern", "Berkshire Energy"]
        buffett_quote = "'It's far better to buy a wonderful company at a fair price than a fair company at a wonderful price.'"
    else:
        moat_level = "QUESTIONABLE"
        level_description = "No durable competitive advantage"
        position_potential = "Watch list only"
        investment_stance = "AVOID - no margin of safety in moat"
        comparable_companies = ["Airlines", "Commodity businesses", "Newspapers (now)"]
        buffett_quote = "'When management with a reputation for brilliance tackles a business with poor economics, the reputation of the business remains intact.'"
    
    # Find strengths and weaknesses
    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    top_strengths = sorted_scores[:3]
    key_weaknesses = sorted_scores[-3:]
    
    # Buffett 20-year test
    twenty_year_test = moat_percentage >= 70
    
    return {
        "company": company_name,
        "moat_level": moat_level,
        "moat_score": round(total_weighted, 1),
        "moat_percentage": round(moat_percentage, 1),
        "max_possible_score": round(max_weighted, 1),
        "assessment": {
            "level_description": level_description,
            "position_potential": position_potential,
            "investment_stance": investment_stance,
            "comparable_companies": comparable_companies
        },
        "detailed_scores": {
            factor: {
                "score": score,
                "weight": MOAT_FACTORS[factor]["weight"],
                "weighted_score": round(score * MOAT_FACTORS[factor]["weight"], 2),
                "description": MOAT_FACTORS[factor]["description"]
            }
            for factor, score in scores.items()
        },
        "analysis": {
            "top_strengths": [
                {"factor": s[0].replace("_", " ").title(), "score": s[1]}
                for s in top_strengths
            ],
            "key_weaknesses": [
                {"factor": w[0].replace("_", " ").title(), "score": w[1]}
                for w in key_weaknesses
            ]
        },
        "buffett_tests": {
            "twenty_year_test": {
                "passed": twenty_year_test,
                "question": "Would I be comfortable owning this for 20 years?",
                "answer": "YES - Durable competitive advantage" if twenty_year_test else "NO - Moat may erode"
            },
            "hundred_billion_test": {
                "question": "Could $100B displace this company?",
                "answer": "NO" if moat_percentage >= 85 else "POSSIBLY" if moat_percentage >= 70 else "YES"
            },
            "pricing_power_test": {
                "passed": scores["pricing_power"] >= 7,
                "question": "Can they raise prices above inflation?",
                "answer": "YES" if scores["pricing_power"] >= 7 else "LIMITED"
            }
        },
        "buffett_quote": buffett_quote
    }


def interactive_scoring() -> dict:
    """Interactive mode for scoring a company's moat."""
    print("\n" + "="*60)
    print("MOAT SCORING - Interactive Mode")
    print("="*60)
    print("\nScore each factor from 1-10:")
    print("  1-3: Weak/None")
    print("  4-6: Moderate")
    print("  7-9: Strong")
    print("  10: Exceptional")
    print("-"*60)
    
    company = input("\nCompany name: ").strip() or "Company"
    
    scores = {}
    for factor, info in MOAT_FACTORS.items():
        print(f"\n{factor.replace('_', ' ').upper()}")
        print(f"  {info['description']}")
        print(f"  Examples: {info['examples'].get('10', '')[:50]}...")
        
        while True:
            try:
                score = int(input("  Score (1-10): "))
                if 1 <= score <= 10:
                    scores[factor] = score
                    break
                print("  Please enter a number between 1 and 10")
            except ValueError:
                print("  Please enter a valid number")
    
    return score_moat(company_name=company, **scores)


def main():
    parser = argparse.ArgumentParser(
        description="Score a company's moat using Buffett's framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Interactive mode:
    python moat_scorer.py --interactive

  Direct scoring:
    python moat_scorer.py --company "Apple" --pricing 9 --switching 9 --brand 10 \\
        --network 7 --cost 7 --scale 8 --regulatory 3 --retention 9 --share 8 --threat 8

  Quick assessment:
    python moat_scorer.py --company "Coca-Cola" --pricing 10 --brand 10 --switching 7

Score guide: 1-3 (weak), 4-6 (moderate), 7-9 (strong), 10 (exceptional)
        """
    )
    
    parser.add_argument('--interactive', '-i', action='store_true',
                        help='Interactive scoring mode')
    parser.add_argument('--company', type=str, default='Company',
                        help='Company name')
    parser.add_argument('--pricing', type=int, default=5,
                        help='Pricing power (1-10)')
    parser.add_argument('--switching', type=int, default=5,
                        help='Switching costs (1-10)')
    parser.add_argument('--network', type=int, default=5,
                        help='Network effects (1-10)')
    parser.add_argument('--cost', type=int, default=5,
                        help='Cost advantage (1-10)')
    parser.add_argument('--brand', type=int, default=5,
                        help='Brand strength (1-10)')
    parser.add_argument('--scale', type=int, default=5,
                        help='Scale economies (1-10)')
    parser.add_argument('--regulatory', type=int, default=5,
                        help='Regulatory moat (1-10)')
    parser.add_argument('--retention', type=int, default=5,
                        help='Customer retention (1-10)')
    parser.add_argument('--share', type=int, default=5,
                        help='Market share trend (1-10)')
    parser.add_argument('--threat', type=int, default=5,
                        help='Competitor threat (10=low threat) (1-10)')
    parser.add_argument('--json', action='store_true',
                        help='Output as JSON')
    
    args = parser.parse_args()
    
    if args.interactive:
        result = interactive_scoring()
    else:
        result = score_moat(
            company_name=args.company,
            pricing_power=args.pricing,
            switching_costs=args.switching,
            network_effects=args.network,
            cost_advantage=args.cost,
            brand_strength=args.brand,
            scale_economies=args.scale,
            regulatory_moat=args.regulatory,
            customer_retention=args.retention,
            market_share_trend=args.share,
            competitor_threat=args.threat
        )
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("\n" + "="*60)
        print(f"MOAT ANALYSIS: {result['company']}")
        print("="*60)
        
        # Level indicator
        level_colors = {
            "INEVITABLE": "🟢🟢🟢",
            "FORMIDABLE": "🟢🟢",
            "STRONG": "🟡",
            "QUESTIONABLE": "🔴"
        }
        
        print(f"\n{level_colors.get(result['moat_level'], '')} MOAT LEVEL: {result['moat_level']}")
        print(f"   Score: {result['moat_percentage']}% ({result['moat_score']}/{result['max_possible_score']})")
        print(f"   {result['assessment']['level_description']}")
        print(f"\n📊 Position Potential: {result['assessment']['position_potential']}")
        print(f"🎯 Stance: {result['assessment']['investment_stance']}")
        
        print("\n💪 TOP STRENGTHS:")
        for s in result['analysis']['top_strengths']:
            print(f"   • {s['factor']}: {s['score']}/10")
        
        print("\n⚠️  KEY WEAKNESSES:")
        for w in result['analysis']['key_weaknesses']:
            print(f"   • {w['factor']}: {w['score']}/10")
        
        print("\n✅ BUFFETT TESTS:")
        for test_name, test in result['buffett_tests'].items():
            status = "✓" if test.get('passed', test.get('answer') in ['NO', 'YES']) else "✗"
            print(f"   {status} {test['question']}")
            print(f"     → {test['answer']}")
        
        print(f"\n💬 {result['buffett_quote']}")
        
        print(f"\n📈 Comparable Companies: {', '.join(result['assessment']['comparable_companies'])}")
        print("="*60)
    
    return result


if __name__ == "__main__":
    main()
