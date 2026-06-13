"""
Telegram Bot for Cryptocurrency Portfolio Optimization
Provides interactive portfolio optimization, risk analysis, and visualization
Supports English and Chinese languages
"""

import os
import sys
import logging
import time
from typing import Dict, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import Settings
from config.constants import BotConstants, PortfolioConstants
from services.data_fetcher import CryptoDataFetcher
from services.wallet_fetcher import WalletDataFetcher
from services.optimizer import PortfolioOptimizer
from services.visualizer import PortfolioVisualizer
from services.rebalancing_alert import RebalancingAlertService
from services.portfolio_diagnostic import PortfolioDiagnosticService
from services.portfolio_strategies import PortfolioStrategyService
from services.market_state import MarketStateDetector
from services.opportunity_scanner import OpportunityScanner
from i18n.translations import TranslationManager
from utils.validators import InputValidator
from utils.log_filters import setup_log_sanitization

from handlers.portfolio import PortfolioHandler
from handlers.wallet import WalletHandler
from handlers.market import MarketHandler
from handlers.callbacks import CallbackHandler


# Conditional import for database storage
if Settings.USE_DATABASE:
    try:
        from utils.db_store import DatabaseStore, create_database_if_not_exists
        DB_AVAILABLE = True
    except ImportError:
        logging.warning("mysql-connector-python not installed. Using file-based storage.")
        logging.info("Install with: pip install mysql-connector-python")
        DB_AVAILABLE = False
else:
    from utils.language_store import LanguageStore
    DB_AVAILABLE = False

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=getattr(logging, Settings.LOG_LEVEL)
)
logger = logging.getLogger(__name__)

# Setup log sanitization to hide sensitive data
setup_log_sanitization()


class PortfolioBot:
    def __init__(self):
        self.user_sessions = {}  # Store user session data
        
        # Initialize storage based on configuration
        if DB_AVAILABLE and Settings.USE_DATABASE:
            # Create database if it doesn't exist
            create_database_if_not_exists(
                host=Settings.DB_HOST,
                port=Settings.DB_PORT,
                user=Settings.DB_USER,
                password=Settings.DB_PASSWORD,
                database=Settings.DB_NAME
            )
            self.language_store = DatabaseStore(
                host=Settings.DB_HOST,
                port=Settings.DB_PORT,
                user=Settings.DB_USER,
                password=Settings.DB_PASSWORD,
                database=Settings.DB_NAME
            )
            logger.info("Using MySQL database for language preferences")
        else:
            self.language_store = LanguageStore()
            logger.info("Using file-based storage for language preferences")
        
        self.translator = TranslationManager(
            default_language=Settings.DEFAULT_LANGUAGE
        )
        
        # Load persisted language preferences (only for file-based storage)
        if not DB_AVAILABLE or not Settings.USE_DATABASE:
            for user_id, lang in self.language_store.get_all_preferences().items():
                self.translator.set_user_language(user_id, lang)
        
        self.data_fetcher = CryptoDataFetcher(
            api_key=Settings.get_coingecko_api_key()
        )
        
        # Initialize wallet data fetcher
        self.wallet_fetcher = WalletDataFetcher(
            etherscan_api_key=os.getenv('ETHERSCAN_API_KEY'),
            covalent_api_key=os.getenv('COVALENT_API_KEY')
        )
        
        # Initialize rebalancing alert service
        db_store_for_alerts = None
        if DB_AVAILABLE and Settings.USE_DATABASE:
            try:
                db_store_for_alerts = DatabaseStore(
                    host=Settings.DB_HOST,
                    port=Settings.DB_PORT,
                    user=Settings.DB_USER,
                    password=Settings.DB_PASSWORD,
                    database=Settings.DB_NAME
                )
            except Exception as e:
                logger.warning(f"Could not initialize DB for alerts: {e}")
        
        self.alert_service = RebalancingAlertService(db_store=db_store_for_alerts)
        
        # Initialize portfolio diagnostic service
        self.diagnostic_service = PortfolioDiagnosticService()
        
        # Layer 2: Portfolio strategy service (Conservative/Balanced/Aggressive)
        self.strategy_service = PortfolioStrategyService(
            risk_free_rate=PortfolioConstants.RISK_FREE_RATE
        )
        
        # Layer 3: Market state detector
        self.market_detector = MarketStateDetector(
            api_key=Settings.get_coingecko_api_key()
        )
        
        # Layer 4: Opportunity scanner
        self.opportunity_scanner = OpportunityScanner(
            api_key=Settings.get_coingecko_api_key()
        )

        # Initialize handlers
        self.portfolio_handler = PortfolioHandler(self)
        self.wallet_handler = WalletHandler(self)
        self.market_handler = MarketHandler(self)
        self.callback_handler = CallbackHandler(self)


    def _get_user_lang(self, user_id: int) -> str:
        """Get user's preferred language"""
        return self.translator.get_user_language(user_id)


    def _store_session(self, user_id: int, data: dict):
        """Store session data for a user with timestamp"""
        if user_id not in self.user_sessions:
            self.user_sessions[user_id] = {}
        self.user_sessions[user_id].update(data)
        self.user_sessions[user_id]['timestamp'] = time.time()


    def _get_session(self, user_id: int) -> dict:
        """Get session data for a user, checking for expiration"""
        session = self.user_sessions.get(user_id)
        if session:
            # Check if session has expired
            if time.time() - session.get('timestamp', 0) > BotConstants.SESSION_EXPIRY:
                del self.user_sessions[user_id]
                return None
        return session


    def _cleanup_sessions(self):
        """Clean up expired sessions"""
        now = time.time()
        expired_users = [
            user_id for user_id, session in self.user_sessions.items()
            if now - session.get('timestamp', 0) > BotConstants.SESSION_EXPIRY
        ]
        for user_id in expired_users:
            del self.user_sessions[user_id]
        if expired_users:
            logger.info(f"Cleaned up {len(expired_users)} expired sessions")

    # =========================================================================
    # Menu builders
    # =========================================================================

    def _build_main_menu(self, user_id: int) -> InlineKeyboardMarkup:
        """Build the main menu as inline keyboard"""
        t = self.translator.t
        keyboard = [
            [
                InlineKeyboardButton(t('btn_market', user_id=user_id), callback_data=BotConstants.CALLBACK_MARKET),
                InlineKeyboardButton(t('btn_alerts', user_id=user_id), callback_data=BotConstants.CALLBACK_ALERTS),
            ],
            [
                InlineKeyboardButton(t('btn_portfolio', user_id=user_id), callback_data=BotConstants.CALLBACK_PORTFOLIO),
                InlineKeyboardButton(t('btn_wallet', user_id=user_id), callback_data=BotConstants.CALLBACK_WALLET),
            ],
            [
                InlineKeyboardButton(t('btn_rebalance', user_id=user_id), callback_data=BotConstants.CALLBACK_REBALANCE),
                InlineKeyboardButton(t('btn_optimize', user_id=user_id), callback_data=BotConstants.CALLBACK_OPTIMIZE),
            ],
            [
                InlineKeyboardButton(t('btn_prices', user_id=user_id), callback_data=BotConstants.CALLBACK_PRICES),
                InlineKeyboardButton(t('btn_coins', user_id=user_id), callback_data=BotConstants.CALLBACK_COINS),
            ],
            [
                InlineKeyboardButton(t('btn_help', user_id=user_id), callback_data=BotConstants.CALLBACK_HELP),
                InlineKeyboardButton(t('btn_lang', user_id=user_id), callback_data=BotConstants.CALLBACK_LANG),
            ],
        ]
        return InlineKeyboardMarkup(keyboard)


    def _back_menu_keyboard(self, user_id: int) -> InlineKeyboardMarkup:
        """Build a single 'Back to Menu' button"""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton(
                self.translator.t('btn_back_menu', user_id=user_id),
                callback_data=BotConstants.CALLBACK_MENU
            )]
        ])


    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command - show welcome + main menu"""
        user_id = update.effective_user.id
        message = self.translator.t('welcome', user_id=user_id)
        keyboard = self._build_main_menu(user_id)
        await update.message.reply_text(
            message, parse_mode='Markdown', reply_markup=keyboard
        )


    async def show_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /menu command - show main menu"""
        user_id = update.effective_user.id
        title = self.translator.t('menu_title', user_id=user_id)
        keyboard = self._build_main_menu(user_id)
        await update.message.reply_text(
            title, parse_mode='Markdown', reply_markup=keyboard
        )


    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command - show help + main menu"""
        user_id = update.effective_user.id
        message = self.translator.t('help_extended', user_id=user_id)
        keyboard = self._back_menu_keyboard(user_id)
        await update.message.reply_text(
            message, parse_mode='Markdown', reply_markup=keyboard
        )


    async def set_language(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /lang command to change language"""
        user_id = update.effective_user.id

        if not context.args:
            current_lang = self.language_store.get_language(user_id, Settings.DEFAULT_LANGUAGE)
            lang_name = "English" if current_lang == 'en' else "中文"
            await update.message.reply_text(
                f"Current language: {lang_name} ({current_lang})\n"
                "Usage: /lang en or /lang zh\n"
                f"当前语言: {lang_name} ({current_lang})\n"
                "用法: /lang en 或 /lang zh"
            )
            return

        lang = context.args[0].lower()
        if lang in ['en', 'zh']:
            # Save to both translator and persistent store
            self.translator.set_user_language(user_id, lang)
            self.language_store.set_language(user_id, lang)
            
            lang_name = "English" if lang == 'en' else "中文"
            await update.message.reply_text(
                f"Language set to: {lang_name}\n"
                f"语言已设置为: {lang_name}"
            )
        else:
            await update.message.reply_text(
                "Unsupported language. Use 'en' for English or 'zh' for Chinese.\n"
                "不支持的语言。使用 'en' 表示英文或 'zh' 表示中文。"
            )


    async def handle_text_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle text messages from users who clicked a menu button
        and are now providing input (wallet address, symbols, etc.)
        """
        user_id = update.effective_user.id

        # Periodic session cleanup (every ~20 requests)
        if not hasattr(self, '_request_counter'):
            self._request_counter = 0
        self._request_counter += 1
        if self._request_counter % 20 == 0:
            self._cleanup_sessions()

        awaiting = context.user_data.get('awaiting_input')

        if not awaiting:
            # No pending input - show menu hint
            keyboard = self._build_main_menu(user_id)
            await update.message.reply_text(
                self.translator.t('menu_title', user_id=user_id),
                parse_mode='Markdown',
                reply_markup=keyboard
            )
            return

        # Clear the awaiting state
        context.user_data.pop('awaiting_input', None)
        text = update.message.text.strip()

        # Route based on what we were waiting for
        if awaiting == 'wallet':
            # Parse address and chain
            parts = text.split()
            address = parts[0]
            chain = parts[1].lower() if len(parts) > 1 else 'ethereum'
            # Create a fake context.args
            context.args = [address, chain]
            await self.wallet_handler.analyze_wallet(update, context)

        elif awaiting == 'portfolio':
            parts = text.split()
            address = parts[0]
            days = int(parts[1]) if len(parts) > 1 else 365
            context.args = [address, str(days)]
            await self.wallet_handler.portfolio_diagnostic(update, context)

        elif awaiting == 'rebalance':
            parts = text.split()
            address = parts[0]
            chain = parts[1].lower() if len(parts) > 1 else 'ethereum'
            context.args = [address, chain]
            await self.wallet_handler.rebalance_portfolio(update, context)

        elif awaiting == 'optimize':
            symbols = text.upper().split()
            context.args = symbols
            await self.portfolio_handler.optimize_portfolio(update, context)

        elif awaiting == 'prices':
            symbols = text.upper().split()
            context.args = symbols
            await self.get_prices(update, context)

        elif awaiting == 'market':
            symbols = text.upper().split()
            context.args = symbols
            await self.market_handler.market_analysis(update, context)


    def _build_coins_text(self, user_id: int) -> str:
        """Build formatted text showing supported coins"""
        coins = list(CryptoConstants.SUPPORTED_COINS.keys())
        coins.sort()
        
        # Split into columns for better readability
        cols = 4
        chunks = [coins[i:i + cols] for i in range(0, len(coins), cols)]
        
        message = self.translator.t('supported_coins_title', user_id=user_id)
        message += self.translator.t('supported_coins_hint', user_id=user_id)
        
        for chunk in chunks:
            row = " | ".join(chunk)
            message += f"\n{row}"
        
        return message


    async def list_coins(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /coins command"""
        user_id = update.effective_user.id
        message = self._build_coins_text(user_id)
        keyboard = self._back_menu_keyboard(user_id)
        await update.message.reply_text(message, parse_mode='Markdown', reply_markup=keyboard)


    async def get_prices(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /prices command"""
        user_id = update.effective_user.id

        if not context.args:
            prompt = self.translator.t('prompt_prices_symbols', user_id=user_id)
            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(prompt, parse_mode='Markdown', reply_markup=keyboard)
            return

        symbols = [arg.upper() for arg in context.args]

        try:
            # Single batched API call - returns price + 24h change + market cap + volume
            prices_data = self.data_fetcher.get_current_prices(symbols)

            if not prices_data:
                keyboard = self._back_menu_keyboard(user_id)
                await update.message.reply_text(
                    self.translator.t('price_data_not_found', user_id=user_id),
                    reply_markup=keyboard
                )
                return

            message = self.translator.t('current_prices_title', user_id=user_id)

            for symbol in symbols:
                if symbol in prices_data:
                    data = prices_data[symbol]
                    price = data.get('price', 0)
                    change_24h = data.get('change_24h', 0) or 0  # Handle None
                    market_cap = data.get('market_cap', 0) or 0
                    volume = data.get('volume_24h', 0) or 0

                    change_emoji = "📈" if change_24h >= 0 else "📉"

                    # Format price smartly
                    if price >= 1000:
                        price_str = f"${price:,.2f}"
                    elif price >= 1:
                        price_str = f"${price:.4f}"
                    elif price >= 0.01:
                        price_str = f"${price:.6f}"
                    else:
                        price_str = f"${price:.10f}"

                    # Format market cap
                    if market_cap >= 1e12:
                        mcap_str = f"${market_cap/1e12:.2f}T"
                    elif market_cap >= 1e9:
                        mcap_str = f"${market_cap/1e9:.2f}B"
                    elif market_cap >= 1e6:
                        mcap_str = f"${market_cap/1e6:.1f}M"
                    else:
                        mcap_str = f"${market_cap:,.0f}"

                    # Format volume
                    if volume >= 1e9:
                        vol_str = f"${volume/1e9:.2f}B"
                    elif volume >= 1e6:
                        vol_str = f"${volume/1e6:.1f}M"
                    else:
                        vol_str = f"${volume:,.0f}"

                    message += (
                        f"*{symbol}*\n"
                        f"  💰 {price_str}\n"
                        f"  {change_emoji} 24h: {change_24h:+.2f}%\n"
                        f"  📊 {self.translator.t('label_market_cap', user_id=user_id)}: {mcap_str}\n"
                        f"  📦 {self.translator.t('label_volume_24h', user_id=user_id)}: {vol_str}\n\n"
                    )
                else:
                    message += self.translator.t('price_not_found', user_id=user_id, symbol=symbol)

            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(message, parse_mode='Markdown', reply_markup=keyboard)

        except Exception as e:
            logger.error(f"Error fetching prices: {e}", exc_info=True)
            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(
                self.translator.t('error_occurred', user_id=user_id, error=str(e)),
                reply_markup=keyboard
            )


def main():
    """Main function to run the bot"""
    try:
        # Get bot token from settings
        token = Settings.get_bot_token()

        # Create bot instance
        bot = PortfolioBot()

        # Create application with custom request configuration
        # Increase timeout for wallet analysis operations
        from telegram.request import HTTPXRequest
        
        request = HTTPXRequest(
            connection_pool_size=8,
            connect_timeout=30.0,
            read_timeout=60.0,  # Increased for wallet analysis
            write_timeout=30.0,
            pool_timeout=30.0
        )
        
        application = Application.builder().token(token).request(request).build()

        # Register handlers
        application.add_handler(CommandHandler("start", bot.start))
        application.add_handler(CommandHandler("menu", bot.show_menu))
        application.add_handler(CommandHandler("help", bot.help_command))
        application.add_handler(CommandHandler("lang", bot.set_language))
        application.add_handler(CommandHandler("coins", bot.list_coins))
        application.add_handler(CommandHandler("prices", bot.get_prices))
        application.add_handler(CommandHandler("portfolio", bot.wallet_handler.portfolio_diagnostic))  # Layer 1: Portfolio diagnostic
        application.add_handler(CommandHandler("wallet", bot.wallet_handler.analyze_wallet))
        application.add_handler(CommandHandler("rebalance", bot.wallet_handler.rebalance_portfolio))   # Layer 2: Dynamic rebalancing
        application.add_handler(CommandHandler("market", bot.market_handler.market_analysis))          # Layer 3: Market state
        application.add_handler(CommandHandler("alerts", bot.market_handler.opportunity_alerts))       # Layer 4: Opportunity alerts
        application.add_handler(CommandHandler("optimize", bot.portfolio_handler.optimize_portfolio))
        application.add_handler(CallbackQueryHandler(bot.callback_handler.button_callback))
        # Text input handler for button-initiated flows
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_text_input))

        # Start the bot
        logger.info("Starting Crypto Portfolio Optimizer Bot...")
        logger.info("Bot is running... Press Ctrl+C to stop")
        
        # Add error handler for conflicts
        async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
            """Handle errors"""
            error = context.error
            if "Conflict" in str(error):
                logger.error("Another bot instance is already running!")
                logger.error("Please stop all other instances and try again.")
                logger.error("On Windows: Task Manager -> End all python.exe processes")
            else:
                logger.error(f"Exception while handling an update: {error}", exc_info=True)
        
        application.add_error_handler(error_handler)
        
        # Run with drop_pending_updates to avoid processing old updates
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True
        )

    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        logger.error("Please set TELEGRAM_BOT_TOKEN in .env file")
        sys.exit(1)
    except Exception as e:
        error_msg = str(e)
        if "Conflict" in error_msg or "409" in error_msg:
            logger.error("Another bot instance is already running!")
            logger.error("Please stop all other instances and try again.")
            logger.error("Quick fix: Open Task Manager, find all python.exe processes, End task, run again")
        else:
            logger.error(f"Failed to start bot: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()

