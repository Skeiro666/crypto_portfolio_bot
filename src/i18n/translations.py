"""
Translation management for multi-language support
Supports English (en) and Chinese (zh)
"""

from enum import Enum
from typing import Dict


class Language(Enum):
    """Supported languages"""
    ENGLISH = 'en'
    CHINESE = 'zh'


# Translation strings
TRANSLATIONS: Dict[str, Dict[str, str]] = {
    # Welcome and help messages
    'welcome': {
        'en': (
            "🚀 *Crypto Portfolio Optimizer Bot*\n\n"
            "Welcome! I help you optimize your cryptocurrency portfolio using Modern Portfolio Theory.\n\n"
            "*Available Commands:*\n"
            "/wallet - Analyze your wallet holdings\n"
            "/optimize - Optimize your portfolio\n"
            "/prices - Get current crypto prices\n"
            "/coins - List supported cryptocurrencies\n"
            "/help - Show this help message\n\n"
            "*Features:*\n"
            "• Wallet Address Analysis\n"
            "• Mean-Variance Portfolio Optimization\n"
            "• Efficient Frontier Analysis\n"
            "• Risk Metrics (VaR, Sharpe Ratio, etc.)\n"
            "• Correlation Analysis\n"
            "• Visual Charts\n\n"
            "To get started, use /wallet with your address or /optimize with cryptocurrencies!"
        ),
        'zh': (
            "🚀 *加密货币投资组合优化机器人*\n\n"
            "欢迎！我使用现代投资组合理论帮助您优化加密货币投资组合。\n\n"
            "*可用命令:*\n"
            "/wallet - 分析您的钱包持仓\n"
            "/optimize - 优化您的投资组合\n"
            "/prices - 获取当前加密货币价格\n"
            "/coins - 列出支持的加密货币\n"
            "/help - 显示此帮助消息\n\n"
            "*功能:*\n"
            "• 钱包地址分析\n"
            "• 均值-方差投资组合优化\n"
            "• 有效前沿分析\n"
            "• 风险指标（VaR、夏普比率等）\n"
            "• 相关性分析\n"
            "• 可视化图表\n\n"
            "要开始使用，请使用 /wallet 加上您的地址或 /optimize 加上加密货币！"
        )
    },

    'help': {
        'en': (
            "*How to use the bot:*\n\n"
            "1. *Analyze Wallet:*\n"
            "   `/wallet 0xYourAddress ethereum`\n"
            "   Analyze holdings from your wallet address\n\n"
            "2. *Optimize Portfolio:*\n"
            "   `/optimize BTC ETH SOL ADA`\n"
            "   Specify 2-10 cryptocurrencies to optimize\n\n"
            "3. *Get Current Prices:*\n"
            "   `/prices BTC ETH`\n"
            "   Check current prices for selected coins\n\n"
            "4. *List Supported Coins:*\n"
            "   `/coins`\n"
            "   See all available cryptocurrencies\n\n"
            "*Supported Chains:* ethereum, bsc, polygon, arbitrum, optimism\n\n"
            "*Optimization Options:*\n"
            "After running /optimize or /wallet, you can choose:\n"
            "• Minimum Volatility - Lowest risk portfolio\n"
            "• Maximum Sharpe Ratio - Best risk-adjusted returns\n"
            "• Custom Weights - Set your own allocation\n\n"
            "*Note:* Historical data covers the last 365 days by default."
        ),
        'zh': (
            "*如何使用机器人:*\n\n"
            "1. *分析钱包:*\n"
            "   `/wallet 0xYourAddress ethereum`\n"
            "   从您的钱包地址分析持仓\n\n"
            "2. *优化投资组合:*\n"
            "   `/optimize BTC ETH SOL ADA`\n"
            "   指定 2-10 个加密货币进行优化\n\n"
            "3. *获取当前价格:*\n"
            "   `/prices BTC ETH`\n"
            "   查看所选代币的当前价格\n\n"
            "4. *列出支持的代币:*\n"
            "   `/coins`\n"
            "   查看所有可用的加密货币\n\n"
            "*支持的链:* ethereum, bsc, polygon, arbitrum, optimism\n\n"
            "*优化选项:*\n"
            "运行 /optimize 或 /wallet 后，您可以选择：\n"
            "• 最小波动率 - 风险最低的投资组合\n"
            "• 最大夏普比率 - 最佳风险调整后收益\n"
            "• 自定义权重 - 设置您自己的配置\n\n"
            "*注意:* 历史数据默认覆盖最近 365 天。"
        )
    },

    'optimization_complete': {
        'en': "✅ *Portfolio Optimization Complete!*\n\n",
        'zh': "✅ *投资组合优化完成！*\n\n"
    },

    'min_volatility_portfolio': {
        'en': "*Minimum Volatility Portfolio:*\n",
        'zh': "*最小波动率投资组合:*\n"
    },

    'max_sharpe_portfolio': {
        'en': "*Maximum Sharpe Ratio Portfolio:*\n",
        'zh': "*最大夏普比率投资组合:*\n"
    },

    'view_buttons_hint': {
        'en': "\nClick the buttons below to view detailed charts!",
        'zh': "\n点击下方按钮查看详细图表！"
    },

    'error_invalid_symbols': {
        'en': "Invalid symbols: {symbols}\nUse /coins to see supported cryptocurrencies.",
        'zh': "无效的代币符号: {symbols}\n使用 /coins 查看支持的加密货币。"
    },

    'error_min_coins': {
        'en': "Please specify at least 2 cryptocurrencies.\nExample: `/optimize BTC ETH SOL`\n\nYou can specify 2-10 cryptocurrencies.",
        'zh': "请至少指定 2 个加密货币。\n示例：`/optimize BTC ETH SOL`\n\n您可以指定 2-10 个加密货币。"
    },

    'error_max_coins': {
        'en': "Maximum 10 cryptocurrencies allowed.",
        'zh': "最多允许 10 个加密货币。"
    },

    'fetching_data': {
        'en': "🔄 Fetching historical data for: {symbols}...\nThis may take a moment.",
        'zh': "🔄 正在获取历史数据: {symbols}...\n这可能需要一点时间。"
    },

    'running_optimization': {
        'en': "⚙️ Running portfolio optimization...",
        'zh': "⚙️ 正在运行投资组合优化..."
    },

    'generating_frontier_chart': {
        'en': "📊 Generating efficient frontier chart...",
        'zh': "📊 正在生成有效前沿图表..."
    },

    'generating_allocation_chart': {
        'en': "🥧 Generating allocation chart...",
        'zh': "🥧 正在生成配置图表..."
    },

    'generating_correlation_chart': {
        'en': "🔗 Generating correlation heatmap...",
        'zh': "🔗 正在生成相关性热力图..."
    },

    'frontier_caption': {
        'en': "Efficient Frontier - Optimal Risk-Return Combinations",
        'zh': "有效前沿 - 最优风险收益组合"
    },

    'allocation_caption': {
        'en': "Portfolio Allocation - {portfolio_type}",
        'zh': "投资组合配置 - {portfolio_type}"
    },

    'correlation_caption': {
        'en': "Asset Correlation Matrix",
        'zh': "资产相关性矩阵"
    },

    'risk_analysis_title': {
        'en': "*Risk Analysis - {portfolio_type}*\n\n",
        'zh': "*风险分析 - {portfolio_type}*\n\n"
    },

    'performance_metrics': {
        'en': "*Performance Metrics:*\n",
        'zh': "*性能指标:*\n"
    },

    'risk_metrics_title': {
        'en': "*Risk Metrics:*\n",
        'zh': "*风险指标:*\n"
    },

    'distribution_title': {
        'en': "*Distribution:*\n",
        'zh': "*分布特征:*\n"
    },

    'var_explanation': {
        'en': "_VaR = Value at Risk, CVaR = Conditional VaR_",
        'zh': "_VaR = 风险价值, CVaR = 条件风险价值_"
    },

    'correlation_matrix_title': {
        'en': "*Correlation Matrix*\n\n",
        'zh': "*相关性矩阵*\n\n"
    },

    'correlation_explanation': {
        'en': (
            "Correlation measures how assets move together:\n"
            "• +1: Perfect positive correlation\n"
            "• 0: No correlation\n"
            "• -1: Perfect negative correlation\n\n"
        ),
        'zh': (
            "相关性衡量资产如何共同变动：\n"
            "• +1: 完全正相关\n"
            "• 0: 无相关性\n"
            "• -1: 完全负相关\n\n"
        )
    },

    'highest_correlations': {
        'en': "*Highest Correlations:*\n",
        'zh': "*最高相关性:*\n"
    },

    'lowest_correlations': {
        'en': "*Lowest Correlations:*\n",
        'zh': "*最低相关性:*\n"
    },

    'diversification_note': {
        'en': "_Diversification benefit comes from low correlations_",
        'zh': "_分散化收益来自低相关性_"
    },

    'session_expired': {
        'en': "Session expired. Please run /optimize again.",
        'zh': "会话已过期。请重新运行 /optimize。"
    },

    'error_occurred': {
        'en': "Error: {error}",
        'zh': "错误: {error}"
    },

    'error_invalid_days': {
        'en': "❌ Invalid number of days. Please provide a valid integer.",
        'zh': "❌ 无效的天数。请提供有效的整数。"
    },

    'chart_warning': {
        'en': "Warning: Could not generate some charts: {error}",
        'zh': "警告: 无法生成某些图表: {error}"
    },

    'supported_coins_header': {
        'en': "*Supported Cryptocurrencies ({count} total):*\n\n",
        'zh': "*支持的加密货币 (共 {count} 个):*\n\n"
    },

    'supported_coins_footer': {
        'en': "\n... and {remaining} more\n\nUse these symbols with /optimize command",
        'zh': "\n... 还有 {remaining} 个\n\n使用这些符号与 /optimize 命令"
    },

    'supported_coins_title': {
        'en': "*📋 Supported Cryptocurrencies:*\n\n",
        'zh': "*📋 支持的加密货币:*\n\n"
    },

    'supported_coins_hint': {
        'en': "Use these symbols with commands like /prices, /optimize, etc.\n\n",
        'zh': "使用这些符号与 /prices、/optimize 等命令。\n\n"
    },

    'current_prices_title': {
        'en': "*Current Cryptocurrency Prices:*\n\n",
        'zh': "*当前加密货币价格:*\n\n"
    },

    'price_not_found': {
        'en': "*{symbol}* - Not found\n\n",
        'zh': "*{symbol}* - 未找到\n\n"
    },

    'button_view_frontier': {
        'en': "📊 View Efficient Frontier",
        'zh': "📊 查看有效前沿"
    },

    'button_view_allocations': {
        'en': "🥧 View Allocations",
        'zh': "🥧 查看配置"
    },

    'button_risk_analysis': {
        'en': "📈 Risk Analysis",
        'zh': "📈 风险分析"
    },

    'button_correlation': {
        'en': "🔗 Correlation Matrix",
        'zh': "🔗 相关性矩阵"
    },

    # Metric labels
    'metric_return': {
        'en': "Return",
        'zh': "收益率"
    },

    'metric_volatility': {
        'en': "Volatility",
        'zh': "波动率"
    },

    'metric_sharpe_ratio': {
        'en': "Sharpe Ratio",
        'zh': "夏普比率"
    },

    'metric_annualized_return': {
        'en': "Annualized Return",
        'zh': "年化收益率"
    },

    'metric_annualized_volatility': {
        'en': "Annualized Volatility",
        'zh': "年化波动率"
    },

    'metric_daily_var': {
        'en': "Daily VaR (95%)",
        'zh': "日 VaR (95%)"
    },

    'metric_daily_cvar': {
        'en': "Daily CVaR (95%)",
        'zh': "日 CVaR (95%)"
    },

    'metric_max_drawdown': {
        'en': "Max Drawdown",
        'zh': "最大回撤"
    },

    'metric_skewness': {
        'en': "Skewness",
        'zh': "偏度"
    },

    'metric_kurtosis': {
        'en': "Kurtosis",
        'zh': "峰度"
    },

    'portfolio_type_min_vol': {
        'en': "Minimum Volatility",
        'zh': "最小波动率"
    },

    'portfolio_type_max_sharpe': {
        'en': "Maximum Sharpe Ratio",
        'zh': "最大夏普比率"
    },

    # Wallet analysis messages
    'wallet_analysis_title': {
        'en': "🔍 **Wallet Analysis**\n\nPlease provide your wallet address and blockchain network.\n\n*Usage:*\n`/wallet 0xYourAddress ethereum`\n`/wallet 0xYourAddress bsc`\n`/wallet 0xYourAddress polygon`\n\n*Supported chains:* ethereum, bsc, polygon, arbitrum, optimism",
        'zh': "🔍 **钱包分析**\n\n请提供您的钱包地址和区块链网络。\n\n*用法:*\n`/wallet 0xYourAddress ethereum`\n`/wallet 0xYourAddress bsc`\n`/wallet 0xYourAddress polygon`\n\n*支持的链:* ethereum, bsc, polygon, arbitrum, optimism"
    },

    'wallet_holdings_title': {
        'en': "Wallet Holdings Summary",
        'zh': "钱包持仓摘要"
    },

    'wallet_total_value': {
        'en': "Total Value",
        'zh': "总价值"
    },

    'wallet_holdings_list': {
        'en': "Holdings",
        'zh': "持仓列表"
    },

    'wallet_analyzing': {
        'en': "🔎 Analyzing wallet on {chain}...\nAddress: `{address}`",
        'zh': "🔎 正在分析 {chain} 上的钱包...\n地址: `{address}`"
    },

    'wallet_fetching_data': {
        'en': "📊 Fetching wallet holdings data...",
        'zh': "📊 正在获取钱包持仓数据..."
    },

    'wallet_no_holdings': {
        'en': "⚠️ No holdings found in this wallet or wallet has no transactions yet.",
        'zh': "⚠️ 此钱包中没有发现持仓，或者钱包还没有交易记录。"
    },

    'wallet_optimize_button': {
        'en': "📊 Optimize This Portfolio",
        'zh': "📊 优化此投资组合"
    },

    'wallet_optimize_tip': {
        'en': "💡 *Tip:* You can now optimize this portfolio based on your actual holdings!",
        'zh': "💡 *提示:* 您现在可以基于实际持仓优化此投资组合！"
    },

    'wallet_min_tokens_error': {
        'en': "⚠️ Need at least {min_count} different tokens for optimization. Currently found: {current_count}",
        'zh': "⚠️ 至少需要 {min_count} 种不同的代币才能进行优化。当前找到: {current_count} 种"
    },

    'wallet_error_invalid_address': {
        'en': "❌ Error: {error}",
        'zh': "❌ 错误: {error}"
    },

    'wallet_error_analysis_failed': {
        'en': "❌ Failed to analyze wallet: {error}\n\nPlease check the address and try again.",
        'zh': "❌ 钱包分析失败: {error}\n\n请检查地址后重试。"
    },

    'wallet_analysis_failed': {
        'en': "❌ Portfolio diagnostic failed: {error}\n\nPlease check the address and try again.",
        'zh': "❌ 钱包诊断失败: {error}\n\n请检查地址后重试。"
    },

    'wallet_optimizing': {
        'en': "📊 Optimizing portfolio from your wallet holdings...\nTokens: {tokens}",
        'zh': "📊 正在从您的钱包持仓优化投资组合...\n代币: {tokens}"
    },

    'wallet_running_optimization': {
        'en': "⚙️ Running optimization algorithms...",
        'zh': "⚙️ 正在运行优化算法..."
    },

    'wallet_current_holdings': {
        'en': "\n\n📍 **Your Current Holdings**:\n",
        'zh': "\n\n📍 **您当前的持仓**:\n"
    },

    'wallet_optimization_failed': {
        'en': "❌ Optimization failed: {error}",
        'zh': "❌ 优化失败: {error}"
    },

    # Layer 2: Rebalance messages
    'rebalance_title': {
        'en': "🎯 **Dynamic Rebalancing**\n\nPlease provide your wallet address.\n\n*Usage:*\n`/rebalance 0xYourAddress ethereum`",
        'zh': "🎯 **动态再平衡**\n\n请提供您的钱包地址。\n\n*用法:*\n`/rebalance 0xYourAddress ethereum`"
    },
    'rebalance_fetching': {
        'en': "🔄 Fetching wallet data and market state...",
        'zh': "🔄 正在获取钱包数据和市场状态..."
    },
    'rebalance_analyzing': {
        'en': "⚙️ Generating Conservative / Balanced / Aggressive strategies...",
        'zh': "⚙️ 正在生成保守/平衡/激进三套策略..."
    },
    'rebalance_no_holdings': {
        'en': "⚠️ No holdings found in this wallet.",
        'zh': "⚠️ 此钱包中未发现持仓。"
    },
    'rebalance_failed': {
        'en': "❌ Rebalancing failed: {error}",
        'zh': "❌ 再平衡分析失败: {error}"
    },

    # Layer 3: Market state messages
    'market_analyzing': {
        'en': "📊 Analyzing market state for: {symbols}...",
        'zh': "📊 正在分析市场状态: {symbols}..."
    },
    'market_failed': {
        'en': "❌ Market analysis failed: {error}",
        'zh': "❌ 市场分析失败: {error}"
    },

    # Layer 4: Opportunity alerts messages
    'alerts_scanning': {
        'en': "🔍 Scanning {count} assets for opportunities...",
        'zh': "🔍 正在扫描 {count} 个资产寻找机会..."
    },
    'alerts_failed': {
        'en': "❌ Opportunity scan failed: {error}",
        'zh': "❌ 机会扫描失败: {error}"
    },
    'alerts_no_opportunities': {
        'en': "😴 No strong opportunities detected today.\nMarket is quiet - patience is key.",
        'zh': "😴 今日未发现明显机会。\n市场平静，耐心等待也是一种策略。"
    },

    # Updated help message
    'help_extended': {
        'en': (
            "*How to use the bot:*\n\n"
            "📊 *Layer 1 - Diagnostics:*\n"
            "   `/portfolio 0xAddress` - Wallet health check\n"
            "   `/wallet 0xAddress ethereum` - Analyze holdings\n\n"
            "🎯 *Layer 2 - Dynamic Rebalancing:*\n"
            "   `/rebalance 0xAddress` - Conservative/Balanced/Aggressive\n\n"
            "📈 *Layer 3 - Market State:*\n"
            "   `/market BTC ETH SOL` - Trend, MA200, RSI analysis\n\n"
            "🔍 *Layer 4 - Opportunity Alerts:*\n"
            "   `/alerts` - Momentum, volatility, mean-reversion scan\n\n"
            "💰 *Other:*\n"
            "   `/optimize BTC ETH SOL` - Mean-Variance optimization\n"
            "   `/prices BTC ETH` - Current prices\n"
            "   `/coins` - Supported coins\n"
            "   `/lang en/zh` - Change language"
        ),
        'zh': (
            "*如何使用机器人:*\n\n"
            "📊 *第一层 - 资产诊断:*\n"
            "   `/portfolio 0x地址` - 钱包体检报告\n"
            "   `/wallet 0x地址 ethereum` - 分析持仓\n\n"
            "🎯 *第二层 - 动态再平衡:*\n"
            "   `/rebalance 0x地址` - 保守/平衡/激进三套方案\n\n"
            "📈 *第三层 - 市场状态:*\n"
            "   `/market BTC ETH SOL` - 趋势、MA200、RSI分析\n\n"
            "🔍 *第四层 - 机会推送:*\n"
            "   `/alerts` - 动量、波动率压缩、超卖反弹扫描\n\n"
            "💰 *其他:*\n"
            "   `/optimize BTC ETH SOL` - 均值方差优化\n"
            "   `/prices BTC ETH` - 当前价格\n"
            "   `/coins` - 支持的代币\n"
            "   `/lang en/zh` - 切换语言"
        )
    },

    # =========================================================================
    # Menu button labels
    # =========================================================================
    'menu_title': {
        'en': "📋 *Main Menu*\n\nChoose a feature:",
        'zh': "📋 *主菜单*\n\n请选择功能："
    },
    'btn_market': {
        'en': "📈 Market State",
        'zh': "📈 市场状态"
    },
    'btn_alerts': {
        'en': "🔍 Opportunity Scan",
        'zh': "🔍 机会扫描"
    },
    'btn_portfolio': {
        'en': "📊 Wallet Checkup",
        'zh': "📊 钱包体检"
    },
    'btn_wallet': {
        'en': "👛 Analyze Wallet",
        'zh': "👛 分析钱包"
    },
    'btn_rebalance': {
        'en': "🎯 Rebalance",
        'zh': "🎯 动态调仓"
    },
    'btn_optimize': {
        'en': "⚙️ Optimize",
        'zh': "⚙️ 组合优化"
    },
    'btn_prices': {
        'en': "💰 Prices",
        'zh': "💰 实时价格"
    },
    'btn_coins': {
        'en': "🪙 Supported Coins",
        'zh': "🪙 支持代币"
    },
    'btn_help': {
        'en': "❓ Help",
        'zh': "❓ 使用帮助"
    },
    'btn_lang': {
        'en': "🌐 Language",
        'zh': "🌐 切换语言"
    },
    'btn_lang_en': {
        'en': "🇬🇧 English",
        'zh': "🇬🇧 English"
    },
    'btn_lang_zh': {
        'en': "🇨🇳 中文",
        'zh': "🇨🇳 中文"
    },
    'btn_back_menu': {
        'en': "⬅️ Back to Menu",
        'zh': "⬅️ 返回菜单"
    },
    'btn_send_address': {
        'en': "Send wallet address",
        'zh': "发送钱包地址"
    },
    'btn_send_symbols': {
        'en': "Send token symbols",
        'zh': "发送代币符号"
    },

    # Prompt messages for button-initiated flows
    'prompt_wallet_address': {
        'en': (
            "🔍 *Wallet Analysis*\n\n"
            "Please send your wallet address:\n"
            "`0xYourAddress`\n\n"
            "Supported chains: ethereum, bsc, polygon, arbitrum, optimism\n"
            "_Format: address chain (e.g. 0xabc... ethereum)_"
        ),
        'zh': (
            "🔍 *钱包分析*\n\n"
            "请发送您的钱包地址：\n"
            "`0xYourAddress`\n\n"
            "支持的链: ethereum, bsc, polygon, arbitrum, optimism\n"
            "_格式: 地址 链名 (如 0xabc... ethereum)_"
        )
    },
    'prompt_portfolio_address': {
        'en': (
            "📊 *Wallet Checkup*\n\n"
            "Please send your wallet address for health check:\n"
            "`0xYourAddress`"
        ),
        'zh': (
            "📊 *钱包体检*\n\n"
            "请发送您的钱包地址进行体检：\n"
            "`0xYourAddress`"
        )
    },
    'prompt_rebalance_address': {
        'en': (
            "🎯 *Dynamic Rebalancing*\n\n"
            "Please send your wallet address:\n"
            "`0xYourAddress`\n\n"
            "I will generate Conservative / Balanced / Aggressive strategies."
        ),
        'zh': (
            "🎯 *动态调仓*\n\n"
            "请发送您的钱包地址：\n"
            "`0xYourAddress`\n\n"
            "我将生成保守/平衡/激进三套调仓方案。"
        )
    },
    'prompt_optimize_symbols': {
        'en': (
            "⚙️ *Portfolio Optimization*\n\n"
            "Please send token symbols (2-10):\n"
            "_Example: BTC ETH SOL ADA_\n\n"
            "Use /coins to see all supported tokens."
        ),
        'zh': (
            "⚙️ *组合优化*\n\n"
            "请发送代币符号 (2-10个)：\n"
            "_示例: BTC ETH SOL ADA_\n\n"
            "使用 /coins 查看所有支持的代币。"
        )
    },
    'prompt_prices_symbols': {
        'en': (
            "💰 *Current Prices*\n\n"
            "Please send token symbols:\n"
            "_Example: BTC ETH SOL_"
        ),
        'zh': (
            "💰 *实时价格*\n\n"
            "请发送代币符号：\n"
            "_示例: BTC ETH SOL_"
        )
    },
    'prompt_market_symbols': {
        'en': (
            "📊 *Market State Analysis*\n\n"
            "Please send the tokens you want to analyze:\n"
            "_Example: BTC ETH SOL AVAX_\n\n"
            "BTC will be used as the market anchor."
        ),
        'zh': (
            "📊 *市场状态分析*\n\n"
            "请发送你想分析的代币：\n"
            "_示例: BTC ETH SOL AVAX_\n\n"
            "BTC 将作为市场锚定基准。"
        )
    },
    'lang_switched': {
        'en': "✅ Language switched to English",
        'zh': "✅ 语言已切换为中文"
    },

    # Price data messages
    'price_data_not_found': {
        'en': "⚠️ No price data found. Please check the token symbols.",
        'zh': "⚠️ 未找到任何价格数据，请检查代币符号是否正确。"
    },

    # Price format labels
    'label_market_cap': {
        'en': "Market Cap",
        'zh': "市值"
    },
    'label_volume_24h': {
        'en': "24h Volume",
        'zh': "24h量"
    },

    # Holdings
    'current_holdings': {
        'en': "📍 **Current Holdings**:",
        'zh': "📍 **当前持仓**:"
    },

    # Rebalancing suggestions
    'rebalancing_suggestion': {
        'en': "\n💡 **Rebalancing Suggestion:**",
        'zh': "\n💡 **优化调仓建议：**"
    },
    'rebalancing_instructions': {
        'en': "To reach the maximum Sharpe ratio portfolio, you need to:",
        'zh': "要达到最大夏普比率组合，您需要执行以下操作："
    },
    'rebalancing_note': {
        'en': "\n⚠️ *Note: The above suggestions are based on historical data. Please consider market conditions when making decisions.*",
        'zh': "\n⚠️ *注意：以上建议基于历史数据，请结合市场情况决策*"
    },

    # Concentration warning
    'concentration_warning': {
        'en': "\n⚠️ **Concentration Warning**",
        'zh': "\n⚠️ **仓位集中度警告**"
    },
    'concentration_risk': {
        'en': "Your {asset} holding is {percentage}% of your portfolio, which poses single-asset risk.",
        'zh': "你的 {asset} 持仓占比 {percentage}%，存在单一资产风险。"
    },
    'concentration_impact': {
        'en': "If {asset} drops 20%, your portfolio will lose ${amount}.",
        'zh': "如果 {asset} 下跌 20%，你的资产将缩水 ${amount}。"
    },

    # General suggestions
    'suggestions': {
        'en': "\n💡 **Suggestions:**",
        'zh': "\n💡 **建议**："
    },
    'suggestion_diversify': {
        'en': "• Consider diversifying to reduce single-asset risk",
        'zh': "• 考虑分散投资，降低单一资产风险"
    },
    'suggestion_reserve': {
        'en': "• Keep some USDT for buying the dip and handling volatility",
        'zh': "• 保留部分 USDT 用于抄底和应对波动"
    },
    'suggestion_disclaimer': {
        'en': "• Optimization results are for reference only, use market judgment",
        'zh': "• 优化结果仅供参考，需结合市场判断"
    },

    # Rebalancing orders
    'rebalancing_no_changes': {
        'en': "Portfolio is already close to optimal allocation, no changes needed",
        'zh': "仓位已接近最优配置，无需调整"
    },
    'buy': {
        'en': "BUY",
        'zh': "买入"
    },
    'sell': {
        'en': "SELL",
        'zh': "卖出"
    },
}


class TranslationManager:
    """Manages translations for multiple languages"""

    def __init__(self, default_language: str = 'en'):
        """
        Initialize translation manager

        Args:
            default_language: Default language code ('en' or 'zh')
        """
        self.default_language = default_language
        # Store user language preferences (user_id -> language)
        self.user_languages: Dict[int, str] = {}

    def set_user_language(self, user_id: int, language: str):
        """
        Set language preference for a user

        Args:
            user_id: Telegram user ID
            language: Language code ('en' or 'zh')
        """
        if language in ['en', 'zh']:
            self.user_languages[user_id] = language

    def get_user_language(self, user_id: int) -> str:
        """
        Get language preference for a user

        Args:
            user_id: Telegram user ID

        Returns:
            Language code
        """
        return self.user_languages.get(user_id, self.default_language)

    def get(self, key: str, language: str = None, **kwargs) -> str:
        """
        Get translated string

        Args:
            key: Translation key
            language: Language code (optional, uses default if not specified)
            **kwargs: Format arguments for the translation string

        Returns:
            Translated string
        """
        lang = language or self.default_language

        if key not in TRANSLATIONS:
            return f"[MISSING: {key}]"

        if lang not in TRANSLATIONS[key]:
            # Fallback to English if translation not available
            lang = 'en'

        text = TRANSLATIONS[key][lang]

        # Format the string if kwargs provided
        if kwargs:
            try:
                text = text.format(**kwargs)
            except KeyError:
                # If formatting fails, return original text
                pass

        return text

    def t(self, key: str, user_id: int = None, **kwargs) -> str:
        """
        Get translated string for a specific user

        Args:
            key: Translation key
            user_id: Telegram user ID (optional)
            **kwargs: Format arguments

        Returns:
            Translated string in user's preferred language
        """
        language = self.get_user_language(user_id) if user_id else self.default_language
        return self.get(key, language, **kwargs)


# Global translation manager instance
translator = TranslationManager()
