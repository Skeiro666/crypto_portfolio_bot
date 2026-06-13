"""
Application constants
Centralized constant definitions for better maintainability
"""


class CryptoConstants:
    """Cryptocurrency related constants"""

    # CoinGecko API base URL
    COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"

    # Supported cryptocurrencies mapping (symbol -> coingecko_id)
    # This is a fallback list for common coins
    # For other coins, the system will try to auto-detect the CoinGecko ID
    SUPPORTED_COINS = {
        'BTC': 'bitcoin',
        'ETH': 'ethereum',
        'BNB': 'binancecoin',
        'SOL': 'solana',
        'XRP': 'ripple',
        'ADA': 'cardano',
        'DOGE': 'dogecoin',
        'POL': 'polygon',
        'MATIC': 'polygon',  # Legacy symbol, now POL
        'DOT': 'polkadot',
        'AVAX': 'avalanche-2',
        'LINK': 'chainlink',
        'UNI': 'uniswap',
        'LTC': 'litecoin',
        'ATOM': 'cosmos',
        'ETC': 'ethereum-classic',
        'XLM': 'stellar',
        'ALGO': 'algorand',
        'VET': 'vechain',
        'FIL': 'filecoin',
        'ICP': 'internet-computer',
        # Additional popular tokens
        'USDT': 'tether',
        'USDC': 'usd-coin',
        'DAI': 'dai',
        'SHIB': 'shiba-inu',
        'TRX': 'tron',
        'TON': 'the-open-network',
        'WBTC': 'wrapped-bitcoin',
        'ARB': 'arbitrum',
        'OP': 'optimism',
        'NEAR': 'near',
        'APT': 'aptos',
        'STX': 'stacks',
        'INJ': 'injective-protocol',
        'HBAR': 'hedera-hashgraph',
        'IMX': 'immutable-x',
        'MKR': 'maker',
        'AAVE': 'aave',
        'GRT': 'the-graph',
        'SNX': 'synthetix-network-token',
        'RUNE': 'thorchain',
        'FTM': 'fantom',
        'SAND': 'the-sandbox',
        'MANA': 'decentraland',
        'CRV': 'curve-dao-token',
        'COMP': 'compound-governance-token',
        'YFI': 'yearn-finance',
        '1INCH': '1inch',
        'BAL': 'balancer',
        'LDO': 'lido-dao',
        'PEPE': 'pepe',
        'FLOKI': 'floki',
        'WIF': 'dogwifcoin',
        'BONK': 'bonk',
        'SUI': 'sui',
        'STRK': 'starknet',
    }

    # Default currency for price data
    DEFAULT_CURRENCY = 'usd'

    # Default historical data period (days)
    DEFAULT_HISTORY_DAYS = 365


class PortfolioConstants:
    """Portfolio optimization constants"""

    # Annualization factor for crypto (365 days)
    ANNUALIZATION_FACTOR = 365

    # Risk-free rate assumption
    RISK_FREE_RATE = 0.02

    # Optimization settings
    MAX_ITERATIONS = 1000
    OPTIMIZATION_METHOD = 'SLSQP'

    # Portfolio constraints
    MIN_WEIGHT = 0.0  # Minimum weight for any asset
    MAX_WEIGHT = 1.0  # Maximum weight for any asset
    WEIGHT_SUM = 1.0  # Weights must sum to 1

    # Efficient frontier
    DEFAULT_FRONTIER_POINTS = 50

    # Risk metrics
    DEFAULT_CONFIDENCE_LEVEL = 0.95

    # Minimum allocation threshold for display (1%)
    MIN_DISPLAY_WEIGHT = 0.01


class BotConstants:
    """Telegram bot constants"""

    # Command descriptions
    COMMANDS = {
        'start': 'Start the bot and see welcome message',
        'help': 'Show help and usage instructions',
        'coins': 'List all supported cryptocurrencies',
        'prices': 'Get current prices (e.g., /prices BTC ETH)',
        'optimize': 'Optimize portfolio (e.g., /optimize BTC ETH SOL)',
        'wallet': 'Analyze wallet holdings (e.g., /wallet 0xAddress ethereum)',
        'portfolio': 'Portfolio diagnostic (e.g., /portfolio 0xAddress)',
        'rebalance': 'Dynamic rebalancing with 3 risk profiles (e.g., /rebalance 0xAddress)',
        'market': 'Market state analysis (BTC/ETH trends, MA200, RSI)',
        'alerts': 'Scan for momentum, volatility, and mean-reversion opportunities',
    }

    # Callback actions
    CALLBACK_FRONTIER = 'frontier'
    CALLBACK_ALLOCATIONS = 'allocations'
    CALLBACK_RISK = 'risk'
    CALLBACK_CORRELATION = 'correlation'

    # Menu callback actions
    CALLBACK_MENU = 'menu'
    CALLBACK_MARKET = 'menu_market'
    CALLBACK_ALERTS = 'menu_alerts'
    CALLBACK_PORTFOLIO = 'menu_portfolio'
    CALLBACK_WALLET = 'menu_wallet'
    CALLBACK_REBALANCE = 'menu_rebalance'
    CALLBACK_OPTIMIZE = 'menu_optimize'
    CALLBACK_PRICES = 'menu_prices'
    CALLBACK_COINS = 'menu_coins'
    CALLBACK_HELP = 'menu_help'
    CALLBACK_LANG = 'menu_lang'
    CALLBACK_LANG_EN = 'menu_lang_en'
    CALLBACK_LANG_ZH = 'menu_lang_zh'

    # Session expiration (seconds) - 1 hour
    SESSION_EXPIRY = 3600

    # Maximum cryptocurrencies in one optimization
    MAX_OPTIMIZE_COINS = 10
    MIN_OPTIMIZE_COINS = 2


class VisualizationConstants:
    """Visualization and chart constants"""

    # Figure settings
    DEFAULT_DPI = 150
    FIGURE_FORMAT = 'png'

    # Efficient frontier chart
    FRONTIER_FIGSIZE = (12, 8)
    FRONTIER_COLORMAP = 'viridis'
    FRONTIER_MARKER_SIZE = 50
    FRONTIER_ALPHA = 0.6

    # Portfolio allocation chart
    ALLOCATION_FIGSIZE = (10, 8)
    ALLOCATION_COLORMAP = 'Set3'
    ALLOCATION_START_ANGLE = 90

    # Correlation heatmap
    HEATMAP_FIGSIZE = (10, 8)
    HEATMAP_COLORMAP = 'RdBu_r'
    HEATMAP_VMIN = -1
    HEATMAP_VMAX = 1

    # Font sizes
    TITLE_FONTSIZE = 14
    LABEL_FONTSIZE = 12
    LEGEND_FONTSIZE = 10
    TICK_LABEL_FONTSIZE = 11
    ANNOTATION_FONTSIZE = 9


class APIConstants:
    """API and request constants"""

    # Request timeout (seconds)
    REQUEST_TIMEOUT = 30

    # Rate limiting
    RATE_LIMIT_DELAY = 1  # seconds between requests

    # Retry settings
    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds
