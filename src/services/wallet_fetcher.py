"""
Wallet Data Service
Fetches wallet holdings from blockchain APIs (Etherscan, BscScan, etc.)
"""

import logging
import requests
from typing import Dict, List, Optional
from config.constants import APIConstants, CryptoConstants

logger = logging.getLogger(__name__)


class WalletDataFetcher:
    """
    Fetches cryptocurrency wallet holdings from blockchain explorers
    Supports: Ethereum, BSC, Polygon, Arbitrum, Optimism
    """

    # Blockchain explorer APIs (V2)
    EXPLORER_APIS = {
        'ethereum': {
            'url': 'https://api.etherscan.io/v2/api',
            'name': 'Ethereum',
            'chainid': '1',
            'type': 'evm'
        },
        'bsc': {
            'url': 'https://api.etherscan.io/v2/api',
            'name': 'Binance Smart Chain',
            'chainid': '56',
            'type': 'evm'
        },
        'polygon': {
            'url': 'https://api.etherscan.io/v2/api',
            'name': 'Polygon',
            'chainid': '137',
            'type': 'evm'
        },
        'arbitrum': {
            'url': 'https://api.etherscan.io/v2/api',
            'name': 'Arbitrum',
            'chainid': '42161',
            'type': 'evm'
        },
        'optimism': {
            'url': 'https://api.etherscan.io/v2/api',
            'name': 'Optimism',
            'chainid': '10',
            'type': 'evm'
        },
        'ton': {
            'url': 'https://tonapi.io/v2',
            'name': 'TON',
            'chainid': '6',
            'type': 'ton'
        }
    }

    def __init__(self, etherscan_api_key: Optional[str] = None, covalent_api_key: Optional[str] = None):
        """
        Initialize wallet data fetcher
        
        Args:
            etherscan_api_key: Optional Etherscan API key for higher rate limits
                              If not provided, will try to load from environment
            covalent_api_key: Optional Covalent API key for complete holdings
                             If not provided, will try to load from environment
        """
        # Try to load API keys from environment if not provided
        if etherscan_api_key is None:
            import os
            from dotenv import load_dotenv
            load_dotenv()
            self.etherscan_api_key = os.getenv('ETHERSCAN_API_KEY')
        else:
            self.etherscan_api_key = etherscan_api_key
        
        if covalent_api_key is None:
            import os
            from dotenv import load_dotenv
            load_dotenv()
            self.covalent_api_key = os.getenv('COVALENT_API_KEY')
        else:
            self.covalent_api_key = covalent_api_key
        
        self.session = requests.Session()

    def get_wallet_holdings(
        self,
        address: str,
        chain: str = 'ethereum'
    ) -> Dict[str, float]:
        """
        Get token holdings for a wallet address
        
        Args:
            address: Wallet address (0x...)
            chain: Blockchain network ('ethereum', 'bsc', 'polygon', etc.)
            
        Returns:
            Dictionary mapping token symbols to USD values
        """
        if chain not in self.EXPLORER_APIS:
            raise ValueError(
                f"Unsupported chain: {chain}. "
                f"Supported: {list(self.EXPLORER_APIS.keys())}"
            )

        # Normalize address: remove spaces
        address = address.strip()
        
        # Get explorer info
        explorer = self.EXPLORER_APIS[chain]
        chain_type = explorer.get('type', 'evm')
        
        if chain_type == 'evm':
            # EVM chain: normalize to lowercase and ensure 0x prefix
            address = address.lower()
            if not address.startswith('0x'):
                address = '0x' + address
            
            # Remove any extra characters
            if len(address) > 42:
                address = address[:42]
            
            # Final validation: must be 0x + 40 hex characters
            if len(address) != 42 or not all(c in '0123456789abcdef' for c in address[2:]):
                raise ValueError(
                    f"Invalid wallet address format: {address}\n"
                    f"Must be a valid EVM address (0x + 40 hex characters)"
                )
        elif chain_type == 'ton':
            # TON chain: address is case-sensitive, keep as-is
            # TON addresses are 51 characters starting with UQ or EQ
            if len(address) != 51 or not address.startswith(('UQ', 'EQ')):
                raise ValueError(
                    f"Invalid TON wallet address format: {address}\n"
                    f"Must be a valid TON address (UQ/EQ + 49 characters)"
                )

        try:
            holdings = {}

            if chain_type == 'evm':
                # Get native balance (ETH, BNB, MATIC, etc.)
                native_balance = self._get_native_balance(address, chain)
                if native_balance > 0:
                    native_symbol = self._get_native_token_symbol(chain)
                    holdings[native_symbol] = native_balance

                # Get ERC20 token balances
                token_balances = self._get_token_balances(address, chain)
                holdings.update(token_balances)
            elif chain_type == 'ton':
                # Get TON wallet holdings
                ton_holdings = self._get_ton_holdings(address)
                holdings.update(ton_holdings)

            return holdings

        except Exception as e:
            raise Exception(f"Error fetching wallet holdings: {str(e)}")

    def _get_native_balance(self, address: str, chain: str) -> float:
        """Get native token balance (ETH, BNB, etc.) in USD using V2 API"""
        explorer = self.EXPLORER_APIS[chain]
        
        params = {
            'chainid': explorer['chainid'],  # V2 API requires chainid
            'module': 'account',
            'action': 'balance',
            'address': address,
            'tag': 'latest'
        }
        
        if self.etherscan_api_key:
            params['apikey'] = self.etherscan_api_key

        try:
            response = self.session.get(
                explorer['url'],
                params=params,
                timeout=APIConstants.REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()

            if data.get('status') == '1' and data.get('result'):
                # Balance is in wei, convert to ether
                balance_wei = int(data['result'])
                balance_eth = balance_wei / 1e18
                
                # Get current price
                native_symbol = self._get_native_token_symbol(chain)
                price = self._get_token_price(native_symbol)
                
                return balance_eth * price
        except Exception as e:
            logger.warning(f"Failed to fetch native balance: {e}")
        
        return 0.0

    def _get_token_balances(self, address: str, chain: str) -> Dict[str, float]:
        """Get ERC20 token balances in USD using Etherscan API"""
        # Use the addresstokenbalance endpoint to get all tokens
        return self._get_token_list_balances(address, chain)

    def _get_token_list_balances(self, address: str, chain: str) -> Dict[str, float]:
        """
        Get all ERC20 token balances for an address
        Tries multiple APIs in order of preference:
        1. DeBank API (free, no key required)
        2. Covalent API (free tier: 50 requests/day)
        3. Etherscan V2 API (fallback, requires API key)
        
        Documentation:
        - DeBank: https://docs.open.debank.com/
        - Covalent: https://www.covalenthq.com/docs/api/
        - Etherscan V2: https://docs.etherscan.io/api-endpoints/accounts
        """
        masked_addr = address[:6] + "..." + address[-4:]
        
        # Try DeBank API first (returns ALL tokens, not just recent transactions)
        try:
            holdings = self._get_debank_holdings(address, chain)
            logger.info(f"Wallet {masked_addr} on {chain}: DeBank returned {len(holdings)} tokens")
            return holdings
        except Exception as e:
            logger.warning(f"DeBank API failed for {masked_addr}: {e}")
        
        # Try Covalent API second
        try:
            holdings = self._get_covalent_holdings(address, chain)
            logger.info(f"Wallet {masked_addr} on {chain}: Covalent returned {len(holdings)} tokens")
            return holdings
        except Exception as e:
            logger.warning(f"Covalent API failed for {masked_addr}: {e}")
        
        # Fallback to Etherscan
        try:
            holdings = self._get_etherscan_holdings(address, chain)
            logger.info(f"Wallet {masked_addr} on {chain}: Etherscan returned {len(holdings)} tokens")
            return holdings
        except Exception as e:
            logger.error(f"All APIs failed for {masked_addr}: {e}")
            raise

    def _get_debank_holdings(self, address: str, chain: str) -> Dict[str, float]:
        """
        Get all token holdings using DeBank Open API (free, no API key required)
        Returns complete list of all ERC20 tokens in the wallet
        
        Documentation: https://docs.open.debank.com/
        Endpoint: https://openapi.debank.com/v1/user/token_list
        """
        holdings = {}
        
        # Map chain name to DeBank chain ID
        chain_map = {
            'ethereum': 'eth',
            'bsc': 'bsc',
            'polygon': 'matic',
            'arbitrum': 'arb',
            'optimism': 'op',
            'avalanche': 'avax',
            'fantom': 'ftm'
        }
        
        debank_chain = chain_map.get(chain.lower())
        if not debank_chain:
            raise ValueError(f"Chain '{chain}' not supported by DeBank")
        
        url = f"https://openapi.debank.com/v1/user/token_list"
        params = {
            'id': address,
            'chain_id': debank_chain,
            'is_all': True  # Get all tokens including small balances
        }
        
        response = self.session.get(url, params=params, timeout=APIConstants.REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        
        total_tokens = len(data)
        skipped_tokens = 0
        
        for token in data:
            symbol = token.get('symbol', '').upper()
            amount = token.get('amount', 0)
            price = token.get('price', 0)
            
            # Skip dust (< $0.01 value)
            value_usd = amount * price
            if value_usd < 0.01 or amount == 0:
                skipped_tokens += 1
                continue
            
            # Handle duplicate symbols - sum their values
            if symbol in holdings:
                holdings[symbol] += value_usd
            else:
                holdings[symbol] = value_usd
            
            logger.debug(f"Found {symbol}: {amount:.6f} (${value_usd:.2f})")
        
        logger.info(f"DeBank API: {total_tokens} total tokens, {skipped_tokens} skipped (dust), {len(holdings)} added to holdings")
        return holdings

    def _get_covalent_holdings(self, address: str, chain: str) -> Dict[str, float]:
        """
        Get all token holdings using Covalent API (free tier available)
        Returns complete list of all ERC20 tokens in the wallet
        
        Documentation: https://www.covalenthq.com/docs/api/
        Free tier: 50 requests/day
        Endpoint: https://api.covalenthq.com/v1/{chain_id}/address/{address}/balances_v2/
        """
        holdings = {}
        
        # Map chain name to Covalent chain ID
        chain_map = {
            'ethereum': 'eth-mainnet',
            'bsc': 'bsc-mainnet',
            'polygon': 'matic-mainnet',
            'arbitrum': 'arbitrum-mainnet',
            'optimism': 'optimism-mainnet',
            'avalanche': 'avalanche-mainnet'
        }
        
        covalent_chain = chain_map.get(chain.lower())
        if not covalent_chain:
            raise ValueError(f"Chain '{chain}' not supported by Covalent")
        
        url = f"https://api.covalenthq.com/v1/{covalent_chain}/address/{address}/balances_v2/"
        params = {
            'quote-currency': 'USD',
            'nft-limit': 0  # Skip NFTs for performance
        }
        
        headers = {}
        if self.covalent_api_key:
            headers['Authorization'] = f'Bearer {self.covalent_api_key}'
        
        response = self.session.get(url, params=params, headers=headers, timeout=APIConstants.REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        
        if data.get('error'):
            raise Exception(f"Covalent API error: {data['error_message']}")
        
        items = data.get('data', {}).get('items', [])
        total_items = len(items)
        skipped_spam = 0
        skipped_dust = 0
        
        for item in items:
            contract_ticker_symbol = item.get('contract_ticker_symbol', '').upper()
            balance = item.get('balance', 0)
            quote = item.get('quote', 0)  # USD value
            is_spam = item.get('is_spam', False)
            
            # Skip spam tokens
            if is_spam:
                skipped_spam += 1
                continue
            
            # Skip dust
            if quote < 0.01 or balance == 0:
                skipped_dust += 1
                continue
            
            # Handle duplicate symbols - sum their values
            if contract_ticker_symbol in holdings:
                holdings[contract_ticker_symbol] += quote
            else:
                holdings[contract_ticker_symbol] = quote
        
        logger.info(f"Covalent API: {total_items} total items, {skipped_spam} skipped (spam), {skipped_dust} skipped (dust), {len(holdings)} added to holdings")
        return holdings

    def _get_etherscan_holdings(self, address: str, chain: str) -> Dict[str, float]:
        """
        Fallback method: Get holdings using Etherscan V2 API
        Uses tokentx to discover tokens from transaction history
        Note: May miss tokens that haven't been traded recently
        
        Strategy:
        1. Fetch multiple pages of token transactions (up to 500)
        2. Extract all unique token contracts
        3. Query balance for each token
        """
        explorer = self.EXPLORER_APIS[chain]
        holdings = {}
        
        try:
            # Step 1: Get recent token transfers to discover which tokens the address holds
            # Fetch multiple pages to get more tokens
            all_token_contracts = {}
            max_pages = 5  # Get up to 5 pages (250 transactions)
            
            for page in range(1, max_pages + 1):
                params = {
                    'chainid': explorer['chainid'],
                    'module': 'account',
                    'action': 'tokentx',
                    'address': address,
                    'page': page,
                    'offset': 50,  # 50 per page
                    'sort': 'desc'
                }
                
                if self.etherscan_api_key:
                    params['apikey'] = self.etherscan_api_key

                response = self.session.get(
                    explorer['url'],
                    params=params,
                    timeout=APIConstants.REQUEST_TIMEOUT
                )
                response.raise_for_status()
                data = response.json()
                
                if data.get('status') != '1' or not data.get('result'):
                    logger.warning(f"Page {page}: Etherscan API returned error")
                    break
                
                # Extract unique token contract addresses
                for tx in data['result']:
                    contract_address = tx.get('contractAddress', '').lower()
                    symbol = tx.get('tokenSymbol', '').upper()
                    decimals = tx.get('tokenDecimal', '18')
                    
                    if contract_address and symbol and contract_address not in all_token_contracts:
                        all_token_contracts[contract_address] = {
                            'symbol': symbol,
                            'decimals': int(decimals)
                        }
                
                logger.debug(f"Page {page}: Found {len(all_token_contracts)} unique tokens so far")
                
                # Stop if we have enough tokens or reached end
                if len(data['result']) < 50:  # Less than full page means last page
                    break
            
            logger.info(f"Total unique tokens found: {len(all_token_contracts)}")
            
            if not all_token_contracts:
                return holdings
            
            # Step 2: Query balance for each token
            for contract_address, token_info in all_token_contracts.items():
                try:
                    explorer = self.EXPLORER_APIS[chain]
                    balance_params = {
                        'chainid': explorer['chainid'],  # V2 API requires chainid
                        'module': 'account',
                        'action': 'tokenbalance',
                        'contractaddress': contract_address,
                        'address': address,
                        'tag': 'latest'
                    }
                    
                    if self.etherscan_api_key:
                        balance_params['apikey'] = self.etherscan_api_key
                    
                    balance_response = self.session.get(
                        explorer['url'],
                        params=balance_params,
                        timeout=APIConstants.REQUEST_TIMEOUT
                    )
                    balance_response.raise_for_status()
                    balance_data = balance_response.json()
                    
                    if balance_data.get('status') == '1' and balance_data.get('result'):
                        balance_str = balance_data['result']
                        balance = int(balance_str) / (10 ** token_info['decimals'])
                        
                        if balance > 0:
                            symbol = token_info['symbol']
                            price = self._get_token_price(symbol)
                            
                            if price > 0:
                                value_usd = balance * price
                                holdings[symbol] = value_usd
                                logger.debug(f"{symbol}: {balance:.4f} (${value_usd:,.2f})")
                    
                    # Respect rate limits (free tier: 5 calls/sec)
                    import time
                    time.sleep(0.3)
                    
                except Exception as e:
                    logger.warning(f"Error fetching balance for {token_info['symbol']}: {e}")
                    continue
            
            logger.info(f"Successfully fetched {len(holdings)} tokens with non-zero balances")
                
        except Exception as e:
            logger.error(f"Failed to fetch token balances: {e}", exc_info=True)
        
        return holdings

    def _get_token_price(self, symbol: str) -> float:
        """
        Get current token price in USD using CoinGecko API
        Falls back to hardcoded prices if API fails
        """
        try:
            # Use centralized symbol-to-id mapping
            coin_id = CryptoConstants.SUPPORTED_COINS.get(symbol.upper())
            if not coin_id:
                # Fallback to hardcoded prices
                return self._get_fallback_price(symbol)
            
            # Try to fetch from CoinGecko
            url = f"https://api.coingecko.com/api/v3/simple/price"
            params = {
                'ids': coin_id,
                'vs_currencies': 'usd'
            }
            
            response = requests.get(url, params=params, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if coin_id in data and 'usd' in data[coin_id]:
                    price = data[coin_id]['usd']
                    logger.debug(f"Fetched price for {symbol}: ${price}")
                    return price
            
        except Exception as e:
            logger.warning(f"Failed to fetch price for {symbol} from CoinGecko: {e}")
        
        # Fallback to hardcoded prices
        return self._get_fallback_price(symbol)
    
    def _get_fallback_price(self, symbol: str) -> float:
        """Fallback hardcoded prices when API fails.
        
        NOTE: These prices are a LAST RESORT and will be inaccurate.
        They exist only to prevent $0 valuations when the API is unreachable.
        Update periodically or remove once CoinGecko API is reliable.
        """
        prices = {
            # Major assets
            'BTC': 105000.0,
            'ETH': 2500.0,
            'BNB': 600.0,
            'SOL': 150.0,
            'TON': 3.5,
            'XRP': 2.2,
            'ADA': 0.75,
            'DOGE': 0.22,
            # Stablecoins
            'USDT': 1.0,
            'USDC': 1.0,
            'DAI': 1.0,
            'PYUSD': 1.0,
            # L1/L2 tokens (POL is the new name for Polygon/MATIC)
            'POL': 0.35,
            'MATIC': 0.35,   # Legacy MATIC (same as POL, kept for backward compatibility)
            'AVAX': 22.0,
            'ARB': 0.40,
            'OP': 1.5,
            'FTM': 0.50,
            'LINK': 14.0,
            'DOT': 4.5,
            'ATOM': 5.0,
            # DeFi tokens
            'UNI': 7.0,
            'AAVE': 250.0,
            'CRV': 0.80,
            'COMP': 50.0,
            'MKR': 1600.0,
            'SNX': 2.0,
            'SUSHI': 0.80,
            'YFI': 5500.0,
            '1INCH': 0.30,
            'BAL': 2.5,
            'LDO': 1.8,
            # Wrapped/staked tokens
            'stETH': 2500.0,
            'WETH': 2500.0,
            'WBTC': 105000.0,
            # Meme / other
            'SHIB': 0.000015,
            'PEPE': 0.00001,
            'HEX': 0.0004,
            'TITANX': 0.0000001,
            'STRK': 0.03,
            'MON': 0.02,
            'S': 0.03,
        }
        
        price = prices.get(symbol.upper(), 0.0)
        if price == 0.0:
            logger.warning(f"No price data available for {symbol}, using $0")
        
        return price

    def _get_native_token_symbol(self, chain: str) -> str:
        """Get native token symbol for a chain"""
        symbols = {
            'ethereum': 'ETH',
            'bsc': 'BNB',
            'polygon': 'MATIC',
            'arbitrum': 'ETH',
            'optimism': 'ETH',
            'ton': 'TON'
        }
        return symbols.get(chain, 'ETH')

    def _get_ton_holdings(self, address: str) -> Dict[str, float]:
        """
        Fetch TON wallet holdings using TonAPI
        
        Args:
            address: TON wallet address (UQ/EQ format)
            
        Returns:
            Dictionary mapping token symbols to USD values
        """
        holdings = {}
        
        try:
            # Fetch wallet info from TonAPI
            url = f"https://tonapi.io/v2/accounts/{address}"
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                # Get native TON balance
                if 'balance' in data:
                    ton_balance = int(data['balance']) / 1e9  # Convert from nanoTON to TON
                    if ton_balance > 0:
                        ton_price = self._get_price('TON')
                        holdings['TON'] = ton_balance * ton_price
                
                # Get jetton (token) balances
                if 'jetton_balances' in data:
                    for jetton in data['jetton_balances']:
                        try:
                            # Get symbol from metadata
                            symbol = jetton.get('symbol', 'UNKNOWN')
                            balance = int(jetton.get('balance', '0'))
                            decimals = int(jetton.get('decimals', 9))
                            
                            if balance > 0 and symbol:
                                # Convert balance to human-readable
                                amount = balance / (10 ** decimals)
                                price = self._get_price(symbol)
                                holdings[symbol] = amount * price
                        except Exception as e:
                            logger.warning(f"Error parsing jetton balance: {e}")
            
            logger.info(f"Fetched TON holdings for address {address[:8]}...")
            
        except Exception as e:
            logger.error(f"Error fetching TON holdings: {e}")
        
        return holdings

    def format_holdings_report(self, holdings: Dict[str, float], user_id: int = None, translator = None) -> str:
        """
        Format wallet holdings as a readable report
        
        Args:
            holdings: Dictionary of token holdings in USD
            user_id: Telegram user ID for i18n
            translator: TranslationManager instance for i18n
            
        Returns:
            Formatted string report
        """
        if not holdings:
            if translator and user_id:
                return translator.t('wallet_no_holdings', user_id=user_id)
            return "No holdings found in this wallet."
        
        total_value = sum(holdings.values())
        
        # Use i18n if available
        if translator and user_id:
            report = f"💰 **{translator.t('wallet_holdings_title', user_id=user_id)}**\n\n"
            report += f"**{translator.t('wallet_total_value', user_id=user_id)}**: ${total_value:,.2f}\n\n"
            report += f"**{translator.t('wallet_holdings_list', user_id=user_id)}**:\n"
        else:
            report = f"💰 **Wallet Holdings Summary**\n\n"
            report += f"**Total Value**: ${total_value:,.2f}\n\n"
            report += "**Holdings**:\n"
        
        # Sort by value (descending)
        sorted_holdings = sorted(holdings.items(), key=lambda x: x[1], reverse=True)
        
        for symbol, value in sorted_holdings:
            percentage = (value / total_value * 100) if total_value > 0 else 0
            report += f"• {symbol}: ${value:,.2f} ({percentage:.1f}%)\n"
        
        return report
