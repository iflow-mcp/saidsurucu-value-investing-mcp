"""
Yahoo Finance Provider (US Markets Only)
Simplified version for US stocks (NASDAQ, NYSE, S&P 500)

This is the main entry point that composes all mixin classes.
For implementation details, see:
- yf_financial.py: Core financial data methods
- yf_analysis.py: Advanced analysis methods (screening, ownership, dividend, analyst, risk)
"""
from .yf_financial import FinancialDataMixin, MARKET_SUFFIXES, MARKET_TIMEZONES
from .yf_analysis import AnalysisMixin


class YahooFinanceProvider(FinancialDataMixin, AnalysisMixin):
    """
    Yahoo Finance data provider for US markets.

    Combines all mixin classes to provide a complete interface:
    - FinancialDataMixin: Company info, financial statements, historical data
    - AnalysisMixin: Stock screening, ownership, dividends, analyst ratings, risk metrics

    Example:
        provider = YahooFinanceProvider()
        info = await provider.get_company_info("AAPL")
        ownership = await provider.get_ownership_data("AAPL")
    """

    def __init__(self):
        pass


# Re-export constants for backward compatibility
__all__ = [
    'YahooFinanceProvider',
    'MARKET_SUFFIXES',
    'MARKET_TIMEZONES',
]
