"""
Cryptocurrency Data Service
Fetches historical price data from CoinGecko API and calculates returns
"""

import pandas as pd
import numpy as np
import requests
import time
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta

from config.constants import CryptoConstants, APIConstants

logger = logging.getLogger(__name__)


class CryptoDataFetcher:
    """
    Fetches cryptocurrency historical data from CoinGecko API
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize data fetcher

        Args:
            api_key: Optional CoinGecko API key for higher rate limits
        """
        self.api_key = api_key
        self.base_url = CryptoConstants.COINGECKO_BASE_URL
        self.session = requests.Session()
        
        # TTL-based cache: {key: (data, timestamp)}
        self._cache: Dict[str, tuple] = {}
        self._cache_ttl = 300  # 5 minutes
        
        # Configure SSL settings
        import ssl
        import certifi
        
        # Create SSL context with modern TLS settings
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        
        # Set TLS minimum version (compatible with different Python versions)
        if hasattr(ssl, 'TLSVersion'):
            # Python 3.7+
            ssl_context.minimum_version = ssl.TLSVersion.TLSv1_2
        else:
            # Older Python versions
            ssl_context.options |= getattr(ssl, 'OP_NO_TLSv1_0', 0)
            ssl_context.options |= getattr(ssl, 'OP_NO_TLSv1_1', 0)
        
        # Create custom adapter with SSL context (compatible with all requests versions)
        class SSLAdapter(requests.adapters.HTTPAdapter):
            def __init__(self, ssl_context=None, **kwargs):
                self.ssl_context = ssl_context
                super().__init__(**kwargs)
            
            def init_poolmanager(self, connections, maxsize, block=False):
                import urllib3
                self.poolmanager = urllib3.poolmanager.PoolManager(
                    num_pools=connections,
                    maxsize=maxsize,
                    block=block,
                    ssl_context=self.ssl_context
                )
        
        # Mount adapter with custom SSL context
        adapter = SSLAdapter(ssl_context=ssl_context, max_retries=3)
        self.session.mount('https://', adapter)
        
        if api_key:
            self.session.headers.update({'x-cg-api-key': api_key})
    
    def _cache_get(self, key: str):
        """Get value from cache if not expired"""
        if key in self._cache:
            data, ts = self._cache[key]
            if time.time() - ts < self._cache_ttl:
                return data
            del self._cache[key]
        return None
    
    def _cache_set(self, key: str, data):
        """Store value in cache"""
        self._cache[key] = (data, time.time())
        # Evict old entries if cache grows too large
        if len(self._cache) > 200:
            now = time.time()
            expired = [k for k, (_, ts) in self._cache.items() if now - ts > self._cache_ttl]
            for k in expired:
                del self._cache[k]
    
    def _make_request_with_retry(self, url: str, params: dict = None, max_retries: int = None) -> requests.Response:
        """
        Make HTTP request with retry logic and rate limiting
        
        Args:
            url: Request URL
            params: Query parameters
            max_retries: Maximum number of retries (default: APIConstants.MAX_RETRIES)
        
        Returns:
            Response object
        
        Raises:
            requests.exceptions.HTTPError: If all retries fail
        """
        if max_retries is None:
            max_retries = APIConstants.MAX_RETRIES
        
        for attempt in range(max_retries):
            try:
                # Add rate limiting delay between requests
                if attempt > 0:
                    delay = APIConstants.RETRY_DELAY * (2 ** attempt)  # Exponential backoff
                    logger.info(f"Retry {attempt + 1}/{max_retries} after {delay}s delay...")
                    time.sleep(delay)
                elif attempt == 0 and hasattr(self, '_last_request_time'):
                    # Rate limiting between different symbols
                    elapsed = time.time() - self._last_request_time
                    if elapsed < APIConstants.RATE_LIMIT_DELAY:
                        sleep_time = APIConstants.RATE_LIMIT_DELAY - elapsed
                        time.sleep(sleep_time)
                
                response = self.session.get(
                    url,
                    params=params,
                    timeout=APIConstants.REQUEST_TIMEOUT
                )
                
                # Check for rate limit error (429)
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', APIConstants.RETRY_DELAY))
                    logger.warning(f"Rate limit hit. Waiting {retry_after}s before retry...")
                    time.sleep(retry_after)
                    continue
                
                response.raise_for_status()
                self._last_request_time = time.time()
                return response
                
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 429 and attempt < max_retries - 1:
                    retry_after = int(e.response.headers.get('Retry-After', APIConstants.RETRY_DELAY * (2 ** attempt)))
                    logger.warning(f"Rate limit hit. Waiting {retry_after}s before retry...")
                    time.sleep(retry_after)
                    continue
                raise
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Request failed: {e}. Retrying...")
                    time.sleep(APIConstants.RETRY_DELAY * (2 ** attempt))
                    continue
                raise
        
        raise Exception(f"Failed after {max_retries} retries")

    def get_supported_coins(self) -> List[str]:
        """
        Get list of supported cryptocurrency symbols

        Returns:
            List of supported crypto symbols
        """
        return list(CryptoConstants.SUPPORTED_COINS.keys())

    def _get_coin_id(self, symbol: str) -> str:
        """
        Get CoinGecko coin ID for a symbol
        First checks the SUPPORTED_COINS mapping, then searches CoinGecko API
        
        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTC', 'ETH')
        
        Returns:
            CoinGecko coin ID
        
        Raises:
            ValueError: If coin not found
        """
        # First check the predefined mapping
        if symbol in CryptoConstants.SUPPORTED_COINS:
            return CryptoConstants.SUPPORTED_COINS[symbol]
        
        # If not in mapping, try to search CoinGecko
        try:
            url = f"{self.base_url}/search"
            params = {'query': symbol}
            
            response = self._make_request_with_retry(url, params)
            data = response.json()
            
            # Check coins results
            if 'coins' in data and len(data['coins']) > 0:
                # Return the first match with exact symbol match
                for coin in data['coins']:
                    if coin.get('symbol', '').upper() == symbol.upper():
                        logger.info(f"Auto-detected {symbol} -> {coin['id']}")
                        # Cache the result for future use
                        CryptoConstants.SUPPORTED_COINS[symbol.upper()] = coin['id']
                        return coin['id']
                
                # If no exact match, use the first result
                first_coin = data['coins'][0]
                logger.warning(f"Using best match for {symbol}: {first_coin['id']} ({first_coin.get('symbol', 'N/A')})")
                CryptoConstants.SUPPORTED_COINS[symbol.upper()] = first_coin['id']
                return first_coin['id']
            
            raise ValueError(f"Coin '{symbol}' not found on CoinGecko")
            
        except Exception as e:
            raise ValueError(
                f"Failed to find CoinGecko ID for '{symbol}': {str(e)}.\n"
                f"Please add it to SUPPORTED_COINS in constants.py or use a valid symbol."
            )

    def fetch_historical_prices(
        self,
        symbols: List[str],
        days: int = CryptoConstants.DEFAULT_HISTORY_DAYS,
        currency: str = CryptoConstants.DEFAULT_CURRENCY
    ) -> pd.DataFrame:
        """
        Fetch historical price data for multiple cryptocurrencies

        Args:
            symbols: List of crypto symbols (e.g., ['BTC', 'ETH'])
            days: Number of days of historical data
            currency: Currency for prices (default: USD)

        Returns:
            DataFrame with columns as symbols and index as dates
        """
        prices_df = pd.DataFrame()

        # Check cache first
        cache_key = f"historical:{','.join(sorted(symbols))}:{days}:{currency}"
        cached = self._cache_get(cache_key)
        if cached is not None:
            logger.debug(f"Cache hit for historical data: {cache_key}")
            return cached

        for symbol in symbols:
            # Use the smart coin ID detection
            try:
                coin_id = self._get_coin_id(symbol)
            except ValueError as e:
                logger.warning(f"Skipping {symbol}: {e}")
                continue

            try:
                # Fetch market chart data
                url = f"{self.base_url}/coins/{coin_id}/market_chart"
                params = {
                    'vs_currency': currency,
                    'days': days
                }

                # Use retry mechanism for rate limiting
                response = self._make_request_with_retry(url, params)
                data = response.json()

                # Extract prices and convert to DataFrame
                prices = data['prices']
                df = pd.DataFrame(prices, columns=['timestamp', 'price'])
                df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
                
                # Resample to daily frequency to ensure alignment across assets
                df.set_index('date', inplace=True)
                df = df[['price']].resample('D').mean()  # Daily average price
                df.rename(columns={'price': symbol}, inplace=True)

                if prices_df.empty:
                    prices_df = df
                else:
                    # Use inner join to keep only dates where all assets have data
                    prices_df = prices_df.join(df, how='inner')

            except Exception as e:
                raise Exception(f"Error fetching data for {symbol}: {str(e)}")

        # Check data quality
        if prices_df.empty:
            raise Exception("No price data available after merging all assets")
        
        if len(prices_df) < 7:
            logger.warning(f"⚠️ Only {len(prices_df)} days of aligned data available. Results may be unstable.")
            logger.warning("Consider using a longer time window for more stable results.")
        
        # Forward fill missing values (should be minimal after inner join)
        prices_df.ffill(inplace=True)
        prices_df.dropna(inplace=True)
        
        logger.info(f"✅ Final dataset: {len(prices_df)} days, {len(prices_df.columns)} assets")

        # Store in cache
        self._cache_set(cache_key, prices_df)

        return prices_df

    def calculate_returns(self, prices_df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate daily returns from price data

        Args:
            prices_df: DataFrame with price data

        Returns:
            DataFrame with daily returns
        """
        returns_df = prices_df.pct_change().dropna()
        return returns_df

    def get_current_prices(
        self,
        symbols: List[str],
        currency: str = CryptoConstants.DEFAULT_CURRENCY
    ) -> Dict[str, float]:
        """
        Get current prices for cryptocurrencies using batched /simple/price API.
        Also returns 24h change, market_cap, volume in the same call.

        Args:
            symbols: List of crypto symbols
            currency: Currency for prices

        Returns:
            Dictionary mapping symbols to price data dicts:
            {
                'BTC': {
                    'price': 65000.0,
                    'change_24h': 2.5,
                    'market_cap': 1200000000000,
                    'volume_24h': 30000000000
                }
            }
        """
        # Resolve coin IDs
        coin_id_map = {}
        for symbol in symbols:
            if symbol in CryptoConstants.SUPPORTED_COINS:
                coin_id_map[symbol] = CryptoConstants.SUPPORTED_COINS[symbol]
            else:
                # Try auto-detect
                try:
                    coin_id = self._get_coin_id(symbol)
                    coin_id_map[symbol] = coin_id
                except ValueError:
                    logger.warning(f"Unknown symbol: {symbol}")

        if not coin_id_map:
            return {}

        coin_ids_str = ','.join(coin_id_map.values())
        
        # Check cache first
        cache_key = f"prices:{coin_ids_str}:{currency}"
        cached = self._cache_get(cache_key)
        if cached is not None:
            logger.debug(f"Cache hit for prices: {coin_ids_str}")
            return cached

        try:
            url = f"{self.base_url}/simple/price"
            params = {
                'ids': coin_ids_str,
                'vs_currencies': currency,
                'include_24hr_change': 'true',
                'include_market_cap': 'true',
                'include_24hr_vol': 'true',
            }

            response = self._make_request_with_retry(url, params)
            data = response.json()

            # Reverse map: coingecko_id -> symbol
            id_to_symbol = {v: k for k, v in coin_id_map.items()}

            prices = {}
            for symbol, coin_id in coin_id_map.items():
                if coin_id in data:
                    entry = data[coin_id]
                    prices[symbol] = {
                        'price': entry.get(currency, 0),
                        'change_24h': entry.get(f'{currency}_24h_change', 0),
                        'market_cap': entry.get(f'{currency}_market_cap', 0),
                        'volume_24h': entry.get(f'{currency}_24h_vol', 0),
                    }

            # Store in cache
            self._cache_set(cache_key, prices)
            return prices

        except Exception as e:
            raise Exception(f"Error fetching current prices: {str(e)}")

    def get_coin_info(self, symbols: List[str]) -> Dict[str, Dict]:
        """
        Get basic information about cryptocurrencies

        Args:
            symbols: List of crypto symbols

        Returns:
            Dictionary with coin information
        """
        info = {}
        for symbol in symbols:
            if symbol in CryptoConstants.SUPPORTED_COINS:
                coin_id = CryptoConstants.SUPPORTED_COINS[symbol]
                try:
                    url = f"{self.base_url}/coins/{coin_id}"
                    params = {
                        'localization': False,
                        'tickers': False,
                        'market_data': True
                    }

                    response = self._make_request_with_retry(
                        url,
                        params=params
                    )
                    data = response.json()

                    info[symbol] = {
                        'name': data.get('name', symbol),
                        'symbol': symbol,
                        'current_price': data.get('market_data', {}).get('current_price', {}).get('usd'),
                        'market_cap': data.get('market_data', {}).get('market_cap', {}).get('usd'),
                        'total_volume': data.get('market_data', {}).get('total_volume', {}).get('usd'),
                        'price_change_24h': data.get('market_data', {}).get('price_change_percentage_24h'),
                        'price_change_7d': data.get('market_data', {}).get('price_change_percentage_7d'),
                        'price_change_30d': data.get('market_data', {}).get('price_change_percentage_30d'),
                    }
                except Exception as e:
                    info[symbol] = {'name': symbol, 'symbol': symbol, 'error': str(e)}

        return info
