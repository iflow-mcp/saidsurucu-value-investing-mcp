"""
Yahoo Finance Provider (US Markets Only)
Simplified version for US stocks (NASDAQ, NYSE, S&P 500)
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


class YahooFinanceProvider:
    def __init__(self):
        pass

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

    # ============================================================================
    # NEW METHODS FOR TOOLS 12-16
    # ============================================================================

    async def screen_stocks(
        self,
        filters: Dict[str, Any] = None,
        preset: str = None,
        limit: int = 25,
        region: str = "US"
    ) -> Dict[str, Any]:
        """
        Screen stocks using yfscreen library with customizable filters.

        Args:
            filters: Dict of filter parameters (e.g., {"pe_ratio_max": 20, "roe_min": 15})
            preset: Preset strategy name ("buffett_style", "value_stocks", etc.)
            limit: Maximum number of results to return
            region: Market region (default: "US")

        Returns:
            Dict with screened stocks and metadata
        """
        try:
            import asyncio

            # Import yfscreen (will be installed as dependency)
            try:
                from yfscreen import Query, Payload, get_data
            except ImportError:
                logger.error("yfscreen library not installed. Install with: pip install yfscreen")
                return {"error": "yfscreen library not installed"}

            # Define preset filters
            presets = {
                "buffett_style": {
                    "pe_ratio_max": 20.0,
                    "roe_min": 15.0,
                    "debt_to_equity_max": 0.5,
                    "operating_margin_min": 15.0,
                    "market_cap_min": 10_000_000_000  # $10B
                },
                "value_stocks": {
                    "pe_ratio_max": 15.0,
                    "pb_ratio_max": 1.5,
                    "dividend_yield_min": 2.0,
                    "market_cap_min": 1_000_000_000  # $1B
                },
                "quality_moat": {
                    "roe_min": 20.0,
                    "debt_to_equity_max": 0.5,
                    "operating_margin_min": 15.0,
                    "current_ratio_min": 1.5
                },
                "dividend_growth": {
                    "dividend_yield_min": 1.5,
                    "payout_ratio_max": 60.0,
                    "revenue_growth_min": 5.0
                }
            }

            # Use preset if specified, otherwise use custom filters
            if preset and preset in presets:
                applied_filters = presets[preset]
            else:
                applied_filters = filters or {}

            # Run screening in executor (yfscreen is sync)
            def _run_screening():
                # Build yfscreen filters from our filter dict
                filters = [["eq", ["region", region.lower()]]]  # Start with region filter

                # Map our filter names to yfscreen field names
                field_mapping = {
                    "pe_ratio_max": "peratio.lasttwelvemonths",
                    "pe_ratio_min": "peratio.lasttwelvemonths",
                    "roe_min": "returnonequity.lasttwelvemonths",
                    "debt_to_equity_max": "totaldebtequity.lasttwelvemonths",
                    "market_cap_min": "intradaymarketcap",
                    "market_cap_max": "intradaymarketcap",
                    "dividend_yield_min": "dividendyield",
                    "pb_ratio_max": "lastclosepricebookvalue.lasttwelvemonths",
                    "operating_margin_min": "netincomemargin.lasttwelvemonths",  # Using net income margin as proxy
                    "current_ratio_min": "currentratio.lasttwelvemonths",
                    "payout_ratio_max": "dividendyield",  # No direct payout ratio, using dividend yield as proxy
                    "revenue_growth_min": "quarterlyrevenuegrowth.quarterly"
                }

                # Build filters for yfscreen
                for key, value in applied_filters.items():
                    if key in field_mapping:
                        field_name = field_mapping[key]

                        # Determine operator based on filter name
                        if "_max" in key:
                            filters.append(["lt", [field_name, value]])
                        elif "_min" in key:
                            filters.append(["gt", [field_name, value]])

                # Create query and payload
                query = Query.create(filters)
                payload = Payload.create("equity", query, size=limit)

                # Get screening results
                results_df = get_data(payload)

                if results_df is None or results_df.empty:
                    return []

                # Convert to list of dicts
                stocks = []
                for _, row in results_df.iterrows():
                    stocks.append({
                        "ticker": row.get("symbol", ""),
                        "company_name": row.get("longName", row.get("shortName", "")),
                        "sector": row.get("sector", None),
                        "industry": row.get("industry", None),
                        "current_price": row.get("regularMarketPrice.raw", 0.0),
                        "market_cap": row.get("marketCap.raw", 0.0),
                        "pe_ratio": row.get("forwardPE.raw", None),
                        "roe": row.get("trailingPE.raw", None),  # ROE not available in yfscreen, using trailing PE as proxy
                        "debt_to_equity": None,  # Not available in yfscreen basic data
                        "dividend_yield": row.get("dividendYield.raw", None),
                    })

                return stocks

            # Run in executor
            loop = asyncio.get_event_loop()
            stocks = await loop.run_in_executor(None, _run_screening)

            from datetime import datetime

            return {
                "stocks": stocks,
                "filters_applied": applied_filters,
                "preset_used": preset,
                "total_matches": len(stocks),
                "results_returned": len(stocks),
                "screening_date": datetime.now().isoformat(),
                "region": region
            }

        except Exception as e:
            logger.exception(f"Error screening stocks")
            return {"error": str(e)}

    async def get_ownership_data(self, ticker: str, market: str = "US") -> Dict[str, Any]:
        """
        Fetches insider transactions and institutional ownership data.

        Returns:
            Dict with insider_transactions, institutional_holders, major_holders, etc.
        """
        try:
            ticker_obj = self._get_ticker(ticker, market=market)
            info = ticker_obj.info

            result = {
                "insider_ownership_pct": info.get('heldPercentInsiders', 0.0),
                "institutional_ownership_pct": info.get('heldPercentInstitutions', 0.0),
                "shares_outstanding": info.get('sharesOutstanding', 0),
                "float_shares": info.get('floatShares', 0),
            }

            # Insider transactions
            try:
                insider_trans = ticker_obj.insider_transactions
                if insider_trans is not None and not insider_trans.empty:
                    result["insider_transactions"] = insider_trans.head(50).to_dict(orient='records')
                else:
                    result["insider_transactions"] = []
            except Exception as e:
                logger.debug(f"Could not fetch insider transactions: {e}")
                result["insider_transactions"] = []

            # Insider purchases
            try:
                insider_purch = ticker_obj.insider_purchases
                if insider_purch is not None and not insider_purch.empty:
                    result["insider_purchases"] = insider_purch.to_dict(orient='records')
                else:
                    result["insider_purchases"] = []
            except Exception as e:
                logger.debug(f"Could not fetch insider purchases: {e}")
                result["insider_purchases"] = []

            # Insider roster holders
            try:
                insider_roster = ticker_obj.insider_roster_holders
                if insider_roster is not None and not insider_roster.empty:
                    result["insider_roster"] = insider_roster.to_dict(orient='records')
                else:
                    result["insider_roster"] = []
            except Exception as e:
                logger.debug(f"Could not fetch insider roster: {e}")
                result["insider_roster"] = []

            # Institutional holders
            try:
                inst_holders = ticker_obj.institutional_holders
                if inst_holders is not None and not inst_holders.empty:
                    result["institutional_holders"] = inst_holders.to_dict(orient='records')
                else:
                    result["institutional_holders"] = []
            except Exception as e:
                logger.debug(f"Could not fetch institutional holders: {e}")
                result["institutional_holders"] = []

            # Mutual fund holders
            try:
                mf_holders = ticker_obj.mutualfund_holders
                if mf_holders is not None and not mf_holders.empty:
                    result["mutualfund_holders"] = mf_holders.to_dict(orient='records')
                else:
                    result["mutualfund_holders"] = []
            except Exception as e:
                logger.debug(f"Could not fetch mutual fund holders: {e}")
                result["mutualfund_holders"] = []

            # Major holders
            try:
                major_holders = ticker_obj.major_holders
                if major_holders is not None and not major_holders.empty:
                    result["major_holders"] = major_holders.to_dict(orient='records')
                else:
                    result["major_holders"] = []
            except Exception as e:
                logger.debug(f"Could not fetch major holders: {e}")
                result["major_holders"] = []

            return result

        except Exception as e:
            logger.exception(f"Error fetching ownership data for {ticker}")
            return {"error": str(e)}

    async def get_dividend_data(self, ticker: str, market: str = "US") -> Dict[str, Any]:
        """
        Fetches dividend history and current dividend metrics.

        Returns:
            Dict with dividend history, current metrics, and payout ratios
        """
        try:
            ticker_obj = self._get_ticker(ticker, market=market)
            info = ticker_obj.info

            result = {
                # Current metrics
                "dividend_rate": info.get('dividendRate'),
                "dividend_yield": info.get('dividendYield'),
                "trailing_annual_dividend_rate": info.get('trailingAnnualDividendRate'),
                "payout_ratio": info.get('payoutRatio'),
                "five_year_avg_yield": info.get('fiveYearAvgDividendYield'),
                "ex_dividend_date": info.get('exDividendDate'),
                "dividend_date": info.get('dividendDate'),
            }

            # Dividend history
            try:
                dividends = ticker_obj.dividends
                if dividends is not None and not dividends.empty:
                    # Get last 5 years of dividends
                    dividend_history = []
                    for date, amount in dividends.items():
                        dividend_history.append({
                            "payment_date": date.strftime('%Y-%m-%d'),
                            "amount": float(amount)
                        })
                    result["dividend_history"] = dividend_history[-60:]  # Last ~5 years (quarterly)
                else:
                    result["dividend_history"] = []
            except Exception as e:
                logger.debug(f"Could not fetch dividend history: {e}")
                result["dividend_history"] = []

            return result

        except Exception as e:
            logger.exception(f"Error fetching dividend data for {ticker}")
            return {"error": str(e)}

    async def get_analyst_data(self, ticker: str, market: str = "US") -> Dict[str, Any]:
        """
        Fetches comprehensive analyst ratings, recommendations, and estimates.
        Enhanced version of get_analyst_estimates with more detail.

        Returns:
            Dict with recommendations, price targets, earnings/revenue estimates, upgrades/downgrades
        """
        try:
            ticker_obj = self._get_ticker(ticker, market=market)
            info = ticker_obj.info

            result = {
                # Price targets
                "target_mean_price": info.get('targetMeanPrice'),
                "target_high_price": info.get('targetHighPrice'),
                "target_low_price": info.get('targetLowPrice'),
                "target_median_price": info.get('targetMedianPrice'),
                "current_price": info.get('currentPrice'),
                "number_of_analysts": info.get('numberOfAnalystOpinions'),

                # Recommendation summary
                "recommendation_key": info.get('recommendationKey'),
                "recommendation_mean": info.get('recommendationMean'),
            }

            # Recommendations (detailed breakdown)
            try:
                recommendations = ticker_obj.recommendations
                if recommendations is not None and not recommendations.empty:
                    latest = recommendations.iloc[-1]
                    result["recommendations"] = {
                        "strong_buy": int(latest.get('strongBuy', 0)),
                        "buy": int(latest.get('buy', 0)),
                        "hold": int(latest.get('hold', 0)),
                        "sell": int(latest.get('sell', 0)),
                        "strong_sell": int(latest.get('strongSell', 0)),
                    }
                else:
                    result["recommendations"] = {}
            except Exception as e:
                logger.debug(f"Could not fetch recommendations: {e}")
                result["recommendations"] = {}

            # Upgrades/downgrades (last 3 months)
            try:
                upgrades_downgrades = ticker_obj.upgrades_downgrades
                if upgrades_downgrades is not None and not upgrades_downgrades.empty:
                    result["upgrades_downgrades"] = upgrades_downgrades.tail(20).to_dict(orient='records')
                else:
                    result["upgrades_downgrades"] = []
            except Exception as e:
                logger.debug(f"Could not fetch upgrades/downgrades: {e}")
                result["upgrades_downgrades"] = []

            # Earnings estimates
            try:
                earnings_est = ticker_obj.earnings_estimate
                if earnings_est is not None and not earnings_est.empty:
                    result["earnings_estimate"] = earnings_est.to_dict()
                else:
                    result["earnings_estimate"] = {}
            except Exception as e:
                logger.debug(f"Could not fetch earnings estimate: {e}")
                result["earnings_estimate"] = {}

            # Revenue estimates
            try:
                revenue_est = ticker_obj.revenue_estimate
                if revenue_est is not None and not revenue_est.empty:
                    result["revenue_estimate"] = revenue_est.to_dict()
                else:
                    result["revenue_estimate"] = {}
            except Exception as e:
                logger.debug(f"Could not fetch revenue estimate: {e}")
                result["revenue_estimate"] = {}

            # Growth estimates
            try:
                growth_est = ticker_obj.growth_estimates
                if growth_est is not None and not growth_est.empty:
                    result["growth_estimates"] = growth_est.to_dict()
                else:
                    result["growth_estimates"] = {}
            except Exception as e:
                logger.debug(f"Could not fetch growth estimates: {e}")
                result["growth_estimates"] = {}

            # EPS trend
            try:
                eps_trend = ticker_obj.eps_trend
                if eps_trend is not None and not eps_trend.empty:
                    result["eps_trend"] = eps_trend.to_dict()
                else:
                    result["eps_trend"] = {}
            except Exception as e:
                logger.debug(f"Could not fetch EPS trend: {e}")
                result["eps_trend"] = {}

            # EPS revisions
            try:
                eps_rev = ticker_obj.eps_revisions
                if eps_rev is not None and not eps_rev.empty:
                    result["eps_revisions"] = eps_rev.to_dict()
                else:
                    result["eps_revisions"] = {}
            except Exception as e:
                logger.debug(f"Could not fetch EPS revisions: {e}")
                result["eps_revisions"] = {}

            return result

        except Exception as e:
            logger.exception(f"Error fetching analyst data for {ticker}")
            return {"error": str(e)}

    async def get_risk_metrics_data(self, ticker: str, market: str = "US") -> Dict[str, Any]:
        """
        Fetches risk metrics including governance, short interest, volatility, and financial health.

        Returns:
            Dict with governance scores, short interest, beta, financial ratios
        """
        try:
            ticker_obj = self._get_ticker(ticker, market=market)
            info = ticker_obj.info

            result = {
                # Governance risk (1-10 scale, 1=best)
                "audit_risk": info.get('auditRisk'),
                "board_risk": info.get('boardRisk'),
                "compensation_risk": info.get('compensationRisk'),
                "shareholder_rights_risk": info.get('shareHolderRightsRisk'),
                "overall_risk": info.get('overallRisk'),

                # Short interest
                "shares_short": info.get('sharesShort'),
                "short_ratio": info.get('shortRatio'),
                "short_percent_of_float": info.get('shortPercentOfFloat'),
                "shares_short_prior_month": info.get('sharesShortPriorMonth'),

                # Volatility
                "beta": info.get('beta'),
                "beta_3y": info.get('beta3Year'),
                "fifty_two_week_high": info.get('fiftyTwoWeekHigh'),
                "fifty_two_week_low": info.get('fiftyTwoWeekLow'),
                "current_price": info.get('currentPrice'),

                # Financial health ratios
                "debt_to_equity": info.get('debtToEquity'),
                "current_ratio": info.get('currentRatio'),
                "quick_ratio": info.get('quickRatio'),
                "total_debt": info.get('totalDebt'),
                "total_cash": info.get('totalCash'),
                "free_cash_flow": info.get('freeCashflow'),

                # Market cap and shares
                "market_cap": info.get('marketCap'),
                "shares_outstanding": info.get('sharesOutstanding'),
                "float_shares": info.get('floatShares'),
            }

            # Get balance sheet for Altman Z-Score components
            try:
                balance_sheet = ticker_obj.quarterly_balance_sheet
                if balance_sheet is not None and not balance_sheet.empty:
                    latest_col = balance_sheet.columns[0]
                    result["total_assets"] = balance_sheet.loc['Total Assets', latest_col] if 'Total Assets' in balance_sheet.index else None
                    result["total_liabilities"] = balance_sheet.loc['Total Liabilities Net Minority Interest', latest_col] if 'Total Liabilities Net Minority Interest' in balance_sheet.index else None
                    result["working_capital"] = balance_sheet.loc['Working Capital', latest_col] if 'Working Capital' in balance_sheet.index else None
                    result["retained_earnings"] = balance_sheet.loc['Retained Earnings', latest_col] if 'Retained Earnings' in balance_sheet.index else None
            except Exception as e:
                logger.debug(f"Could not fetch balance sheet for Z-Score: {e}")

            # Get income statement for interest coverage
            try:
                income_stmt = ticker_obj.quarterly_income_stmt
                if income_stmt is not None and not income_stmt.empty:
                    latest_col = income_stmt.columns[0]
                    result["ebit"] = income_stmt.loc['EBIT', latest_col] if 'EBIT' in income_stmt.index else None
                    result["interest_expense"] = income_stmt.loc['Interest Expense', latest_col] if 'Interest Expense' in income_stmt.index else None
                    result["revenue"] = income_stmt.loc['Total Revenue', latest_col] if 'Total Revenue' in income_stmt.index else None
            except Exception as e:
                logger.debug(f"Could not fetch income statement for coverage: {e}")

            return result

        except Exception as e:
            logger.exception(f"Error fetching risk metrics for {ticker}")
            return {"error": str(e)}
