"""
Value Investing Provider - Base Mixin
Helper methods and utilities for value investing calculations
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class ValueInvestingBaseMixin:
    """Base mixin with helper methods for value investing calculations."""

    def _extract_value_from_statement(
        self, statement: Dict[str, Any], item_name: str, period_index: int = 0
    ) -> float:
        """
        Extract a value from a financial statement.

        Args:
            statement: Financial statement from yfinance (balance sheet, income, cash flow)
            item_name: Name of the line item to extract
            period_index: Which period to extract (0 = most recent)

        Returns:
            Extracted value as float, or 0.0 if not found
        """
        try:
            if "error" in statement:
                logger.warning(f"Statement contains error: {statement['error']}")
                return 0.0

            table = statement.get("table", [])
            if not table:
                logger.warning("Empty statement table")
                return 0.0

            # Find the row matching item_name
            for row in table:
                item = row.get("Item", "")
                if item_name.lower() in item.lower():
                    # Get column names (dates)
                    columns = [k for k in row.keys() if k != "Item"]
                    if period_index < len(columns):
                        value = row.get(columns[period_index])
                        if value is not None and str(value) != 'nan':
                            return float(value)

            logger.debug(f"Item '{item_name}' not found in statement")
            return 0.0

        except Exception as e:
            logger.exception(f"Error extracting value for {item_name}: {e}")
            return 0.0

    def _calculate_wc_change(self, balance_sheet: Dict[str, Any]) -> float:
        """
        Calculate change in working capital.

        Working Capital = Current Assets - Current Liabilities
        ΔWC = WC(current) - WC(previous)
        """
        try:
            # Extract current assets and liabilities for 2 most recent periods
            current_assets_now = self._extract_value_from_statement(
                balance_sheet, "Current Assets", 0
            )
            current_liabilities_now = self._extract_value_from_statement(
                balance_sheet, "Current Liabilities", 0
            )

            current_assets_prev = self._extract_value_from_statement(
                balance_sheet, "Current Assets", 1
            )
            current_liabilities_prev = self._extract_value_from_statement(
                balance_sheet, "Current Liabilities", 1
            )

            wc_now = current_assets_now - current_liabilities_now
            wc_prev = current_assets_prev - current_liabilities_prev

            wc_change = wc_now - wc_prev
            logger.debug(f"Working capital change: {wc_change:,.0f}")

            return wc_change

        except Exception as e:
            logger.exception(f"Error calculating working capital change: {e}")
            return 0.0

    def _assess_oe_quality(self, oe_ratio: float) -> str:
        """
        Assess Owner Earnings quality based on OE/NI ratio.

        Args:
            oe_ratio: Owner Earnings / Net Income ratio

        Returns:
            Quality assessment: EXCELLENT, GOOD, FAIR, POOR
        """
        if oe_ratio >= 1.0:
            return "EXCELLENT"  # OE >= Net Income (strong cash generation)
        elif oe_ratio >= 0.8:
            return "GOOD"       # OE = 80-100% of NI
        elif oe_ratio >= 0.6:
            return "FAIR"       # OE = 60-80% of NI
        else:
            return "POOR"       # OE < 60% of NI (weak cash generation)
