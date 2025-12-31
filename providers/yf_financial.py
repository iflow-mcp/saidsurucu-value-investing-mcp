"""
Yahoo Finance Provider - Financial Data Mixin
Core financial data methods for US markets (NASDAQ, NYSE, S&P 500)
"""
import yfinance as yf
import logging
from typing import Dict, Any, List
import pandas as pd

logger = logging.getLogger(__name__)

# Market configuration - US only
MARKET_SUFFIXES = {
    "US": "",
    "NYSE": "",
    "NASDAQ": "",
}

MARKET_TIMEZONES = {
    "US": "America/New_York",
    "NYSE": "America/New_York",
    "NASDAQ": "America/New_York",
}


class FinancialDataMixin:
    """Mixin providing core financial data methods."""

    def _get_ticker(self, ticker: str, market: str = "US") -> yf.Ticker:
        """
        Returns a yfinance Ticker object for US markets.

        Args:
            ticker: Stock ticker symbol (e.g., 'AAPL', 'MSFT')
            market: Market identifier ('US', 'NYSE', 'NASDAQ')

        Returns:
            yfinance Ticker object
        """
        ticker = ticker.upper().strip()
        suffix = MARKET_SUFFIXES.get(market.upper(), "")

        # Only append suffix if not already present
        if suffix and not ticker.endswith(suffix):
            ticker += suffix

        return yf.Ticker(ticker)

    def _get_timezone(self, market: str = "US") -> str:
        """Returns the timezone for the specified market."""
        return MARKET_TIMEZONES.get(market.upper(), "UTC")

    def _financial_statement_to_dict_list(self, df) -> List[Dict[str, Any]]:
        """
        Converts a yfinance financial statement DataFrame to a list of dicts.
        Robustly handles column types.
        """
        if df.empty:
            return []

        df_copy = df.copy()

        # Convert columns to strings, handling different types
        new_columns = []
        for col in df_copy.columns:
            try:
                if hasattr(col, 'strftime'):
                    new_columns.append(col.strftime('%Y-%m-%d'))
                elif isinstance(col, pd.Timestamp):
                    new_columns.append(col.strftime('%Y-%m-%d'))
                elif pd.api.types.is_datetime64_any_dtype(col):
                    new_columns.append(pd.Timestamp(col).strftime('%Y-%m-%d'))
                else:
                    new_columns.append(str(col))
            except Exception as e:
                logger.debug(f"Error converting column {col}: {e}")
                new_columns.append(str(col))

        df_copy.columns = new_columns

        # Reset the index to make the financial item names a column
        df_reset = df_copy.reset_index()
        df_reset = df_reset.rename(columns={'index': 'Item'})

        return df_reset.to_dict(orient='records')

    async def get_company_info(
        self,
        ticker: str,
        market: str = "US",
        max_retries: int = 3,
        base_delay: float = 1.0
    ) -> Dict[str, Any]:
        """
        Fetches company profile information from Yahoo Finance with retry logic.

        Args:
            ticker: Stock ticker symbol
            market: Market identifier (default: "US")
            max_retries: Maximum number of retry attempts (default: 3)
            base_delay: Base delay in seconds for exponential backoff (default: 1.0)

        Returns:
            Dictionary with company information or error
        """
        import asyncio

        for attempt in range(max_retries):
            try:
                ticker_obj = self._get_ticker(ticker, market=market)
                info = ticker_obj.info

                # Check if we got meaningful data (not all None)
                required_fields = ["symbol", "longName", "marketCap"]
                has_data = any(info.get(field) is not None for field in required_fields)

                if has_data or attempt == max_retries - 1:
                    return {
                        "symbol": info.get('symbol'),
                        "longName": info.get('longName'),
                        "sector": info.get('sector'),
                        "industry": info.get('industry'),
                        "fullTimeEmployees": info.get('fullTimeEmployees'),
                        "longBusinessSummary": info.get('longBusinessSummary'),
                        "city": info.get('city'),
                        "country": info.get('country'),
                        "website": info.get('website'),
                        "marketCap": info.get('marketCap'),
                        "sharesOutstanding": info.get('sharesOutstanding'),
                        "fiftyTwoWeekLow": info.get('fiftyTwoWeekLow'),
                        "fiftyTwoWeekHigh": info.get('fiftyTwoWeekHigh'),
                        "beta": info.get('beta'),
                        "trailingPE": info.get('trailingPE'),
                        "forwardPE": info.get('forwardPE'),
                        "dividendYield": info.get('dividendYield'),
                        "currency": info.get('currency'),
                        "currentPrice": info.get('currentPrice'),
                    }

                # Data incomplete, retry
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)  # Exponential backoff
                    logger.debug(f"Incomplete data for {ticker}, retrying in {delay}s (attempt {attempt + 1}/{max_retries})")
                    await asyncio.sleep(delay)

            except Exception as e:
                if attempt == max_retries - 1:
                    logger.exception(f"Error fetching company info for {ticker} after {max_retries} attempts")
                    return {"error": str(e)}

                delay = base_delay * (2 ** attempt)
                logger.debug(f"Error fetching {ticker}, retrying in {delay}s: {e}")
                await asyncio.sleep(delay)

        return {"error": "Max retries exceeded"}

    async def get_balance_sheet(self, ticker: str, period_type: str = "quarterly", market: str = "US") -> Dict[str, Any]:
        """Fetches annual or quarterly balance sheet."""
        try:
            ticker_obj = self._get_ticker(ticker, market=market)
            data = ticker_obj.quarterly_balance_sheet if period_type == 'quarterly' else ticker_obj.balance_sheet
            records = self._financial_statement_to_dict_list(data)
            return {"table": records}
        except Exception as e:
            logger.exception(f"Error fetching balance sheet for {ticker}")
            return {"error": str(e)}

    async def get_income_statement(self, ticker: str, period_type: str = "quarterly", market: str = "US") -> Dict[str, Any]:
        """Fetches annual or quarterly income statement (P/L)."""
        try:
            ticker_obj = self._get_ticker(ticker, market=market)
            data = ticker_obj.quarterly_income_stmt if period_type == 'quarterly' else ticker_obj.income_stmt
            records = self._financial_statement_to_dict_list(data)
            return {"table": records}
        except Exception as e:
            logger.exception(f"Error fetching income statement for {ticker}")
            return {"error": str(e)}

    async def get_cash_flow(self, ticker: str, period_type: str = "quarterly", market: str = "US") -> Dict[str, Any]:
        """Fetches annual or quarterly cash flow statement."""
        try:
            ticker_obj = self._get_ticker(ticker, market=market)
            data = ticker_obj.quarterly_cashflow if period_type == 'quarterly' else ticker_obj.cashflow
            records = self._financial_statement_to_dict_list(data)
            return {"table": records}
        except Exception as e:
            logger.exception(f"Error fetching cash flow statement for {ticker}")
            return {"error": str(e)}

    async def get_historical_data(
        self,
        ticker: str,
        period: str = "1mo",
        interval: str = "1d",
        start_date: str = None,
        end_date: str = None,
        market: str = "US"
    ) -> Dict[str, Any]:
        """Fetches historical OHLCV data."""
        try:
            ticker_obj = self._get_ticker(ticker, market=market)

            if start_date or end_date:
                hist_df = ticker_obj.history(start=start_date, end=end_date, interval=interval)
            else:
                hist_df = ticker_obj.history(period=period, interval=interval)

            if hist_df.empty:
                return {"data_points": []}

            data_points = []
            for index, row in hist_df.iterrows():
                data_points.append({
                    'date': index.strftime('%Y-%m-%d'),
                    'open': row['Open'],
                    'high': row['High'],
                    'low': row['Low'],
                    'close': row['Close'],
                    'volume': row['Volume']
                })

            return {"data_points": data_points}

        except Exception as e:
            logger.exception(f"Error fetching historical data for {ticker}")
            return {"error": str(e)}

    async def get_current_price(self, ticker: str, market: str = "US") -> float:
        """Gets current stock price."""
        try:
            ticker_obj = self._get_ticker(ticker, market=market)
            info = ticker_obj.info
            return info.get('currentPrice') or info.get('regularMarketPrice')
        except Exception:
            logger.exception(f"Error fetching current price for {ticker}")
            return None

    async def get_analyst_estimates(self, ticker: str, market: str = "US") -> Dict[str, Any]:
        """Fetches analyst growth estimates, price targets, and recommendations."""
        try:
            ticker_obj = self._get_ticker(ticker, market=market)

            # Growth estimates
            growth_estimates = {}
            try:
                if hasattr(ticker_obj, 'growth_estimates') and ticker_obj.growth_estimates is not None:
                    growth_df = ticker_obj.growth_estimates
                    if not growth_df.empty:
                        growth_estimates = growth_df.to_dict()
            except Exception as e:
                logger.debug(f"Could not fetch growth estimates: {e}")

            # Analyst price targets
            price_targets = {}
            try:
                targets = ticker_obj.analyst_price_targets
                if targets is not None and isinstance(targets, dict):
                    price_targets = {
                        'current': targets.get('current'),
                        'mean': targets.get('mean'),
                        'low': targets.get('low'),
                        'high': targets.get('high'),
                    }
            except Exception as e:
                logger.debug(f"Could not fetch price targets: {e}")

            # Recommendations
            recommendations = {}
            try:
                if hasattr(ticker_obj, 'recommendations') and ticker_obj.recommendations is not None:
                    rec_df = ticker_obj.recommendations
                    if not rec_df.empty:
                        # Get the most recent recommendation
                        latest = rec_df.iloc[-1].to_dict()
                        recommendations = {
                            'period': latest.get('period', 'current'),
                            'strongBuy': int(latest.get('strongBuy', 0)),
                            'buy': int(latest.get('buy', 0)),
                            'hold': int(latest.get('hold', 0)),
                            'sell': int(latest.get('sell', 0)),
                            'strongSell': int(latest.get('strongSell', 0)),
                        }
            except Exception as e:
                logger.debug(f"Could not fetch recommendations: {e}")

            # Recommendation summary from info
            info = ticker_obj.info
            recommendation_summary = {
                'recommendationMean': info.get('recommendationMean'),
                'recommendationKey': info.get('recommendationKey'),
            }

            return {
                "growth_estimates": growth_estimates,
                "price_targets": price_targets,
                "recommendations": recommendations,
                "recommendation_summary": recommendation_summary,
            }
        except Exception as e:
            logger.exception(f"Error fetching analyst estimates for {ticker}")
            return {"error": str(e)}

    async def get_treasury_yield(self, symbol: str = "^TNX") -> float:
        """
        Fetches 10-Year Treasury yield for discount rate calculations.
        Returns yield as decimal (e.g., 0.045 for 4.5%)
        """
        try:
            ticker_obj = self._get_ticker(symbol, market="US")
            info = ticker_obj.info
            # Treasury yield is typically in the 'previousClose' field
            yield_pct = info.get('regularMarketPrice') or info.get('previousClose')
            if yield_pct:
                return yield_pct / 100  # Convert percentage to decimal
            return 0.045  # Default 4.5% if not available
        except Exception as e:
            logger.warning(f"Could not fetch treasury yield, using default 4.5%: {e}")
            return 0.045
