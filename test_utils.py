"""
Test Utilities and Validators for Value Investing MCP Server Tests

Contains helper functions for printing, formatting, recording results,
and validation functions for each tool type.
"""
import time
from typing import Any, Dict, Optional, Tuple

from test_configs import (
    VALIDATION_RULES,
    get_tool_name,
    get_tool_description,
)

# Global test statistics
test_stats = {
    "total_tests": 0,
    "passed": 0,
    "failed": 0,
    "errors": [],
    "start_time": None,
    "end_time": None,
}


# ===== HELPER FUNCTIONS =====

def print_header():
    """Print test suite header."""
    print("=" * 60)
    print(" VALUE INVESTING MCP CLIENT - TEST SUITE")
    print("=" * 60)
    print()


def print_tool_header(tool_id: int):
    """Print tool section header."""
    tool_name = get_tool_name(tool_id)
    tool_desc = get_tool_description(tool_id)
    print("-" * 60)
    print(f"[TOOL {tool_id}] {tool_name}")
    print(f"Description: {tool_desc}")
    print("-" * 60)


def print_test_info(test_num: int, total: int, description: str):
    """Print test case info."""
    print(f"\nTest {test_num}/{total}: {description}")


def print_success(message: str, duration: float):
    """Print success message."""
    print(f"  PASSED: {message}")
    print(f"  Duration: {duration:.2f}s")


def print_failure(message: str, error: str, duration: float):
    """Print failure message."""
    print(f"  FAILED: {message}")
    print(f"  Error: {error}")
    print(f"  Duration: {duration:.2f}s")


def print_tool_summary(passed: int, total: int):
    """Print tool test summary."""
    status = "PASSED" if passed == total else "FAILED"
    print(f"\nSummary: {passed}/{total} passed {status}\n")


def print_final_summary():
    """Print final test suite summary."""
    print("=" * 60)
    print("FINAL SUMMARY")
    print("=" * 60)
    print(f"Total Tools Tested: 17")
    print(f"Total Test Cases: {test_stats['total_tests']}")
    print(f"Passed: {test_stats['passed']} PASSED")
    print(f"Failed: {test_stats['failed']} FAILED")

    if test_stats['start_time'] and test_stats['end_time']:
        duration = test_stats['end_time'] - test_stats['start_time']
        print(f"Total Duration: {duration:.2f}s")

    if test_stats['failed'] > 0:
        print("\nFailed Tests:")
        for error in test_stats['errors']:
            print(f"  - {error}")

    print("=" * 60)


def format_currency(amount: float) -> str:
    """Format currency in billions."""
    if abs(amount) >= 1_000_000_000:
        return f"${amount / 1_000_000_000:.2f}B"
    elif abs(amount) >= 1_000_000:
        return f"${amount / 1_000_000:.2f}M"
    else:
        return f"${amount:,.2f}"


def record_test_result(passed: bool, error_msg: Optional[str] = None):
    """Record test result in global statistics."""
    test_stats['total_tests'] += 1
    if passed:
        test_stats['passed'] += 1
    else:
        test_stats['failed'] += 1
        if error_msg:
            test_stats['errors'].append(error_msg)


def reset_test_stats():
    """Reset test statistics for a new run."""
    test_stats['total_tests'] = 0
    test_stats['passed'] = 0
    test_stats['failed'] = 0
    test_stats['errors'] = []
    test_stats['start_time'] = None
    test_stats['end_time'] = None


# ===== VALIDATION FUNCTIONS =====

def validate_owner_earnings(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate owner earnings result."""
    try:
        rules = VALIDATION_RULES['owner_earnings']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate quality score
        if result['quality_score'] not in rules['quality_scores']:
            return False, f"Invalid quality score: {result['quality_score']}"

        # Validate OE ratio
        if result['oe_to_net_income_ratio'] < rules['min_oe_ratio']:
            return False, f"OE ratio too low: {result['oe_to_net_income_ratio']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_intrinsic_value(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate intrinsic value result."""
    try:
        rules = VALIDATION_RULES['intrinsic_value']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate IV per share
        if result['intrinsic_value_per_share'] <= 0:
            return False, "Intrinsic value must be positive"

        # Validate projections count
        if len(result['projections']) != rules['projections_count']:
            return False, f"Expected {rules['projections_count']} projections, got {len(result['projections'])}"

        # Validate growth rate
        if not (rules['min_growth_rate'] <= result['growth_rate_y1_5'] <= rules['max_growth_rate']):
            return False, f"Growth rate out of range: {result['growth_rate_y1_5']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_moat_score(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate moat score result."""
    try:
        rules = VALIDATION_RULES['moat_score']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate score range
        if not (rules['min_score'] <= result['total_score'] <= rules['max_score']):
            return False, f"Score out of range: {result['total_score']}"

        # Validate strength
        if result['moat_strength'] not in rules['strength_options']:
            return False, f"Invalid moat strength: {result['moat_strength']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_margin_of_safety(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate margin of safety result."""
    try:
        rules = VALIDATION_RULES['margin_of_safety']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate recommendation
        if result['recommendation'] not in rules['recommendations']:
            return False, f"Invalid recommendation: {result['recommendation']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_position_size(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate position size result."""
    try:
        rules = VALIDATION_RULES['position_size']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate position range
        if not (rules['min_position'] <= result['recommended_position_pct'] <= rules['max_position']):
            return False, f"Position out of range: {result['recommended_position_pct']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_buffett_indicator(result: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate Buffett indicator result."""
    try:
        rules = VALIDATION_RULES['buffett_indicator']

        # Check required fields
        for field in rules['required_fields']:
            if field not in result:
                return False, f"Missing required field: {field}"

        # Validate indicator is positive
        if result['buffett_indicator'] < rules['min_indicator']:
            return False, f"Indicator must be positive: {result['buffett_indicator']}"

        return True, None
    except Exception as e:
        return False, f"Validation error: {str(e)}"
