"""Wallet analysis handlers"""

import asyncio
import logging
from typing import Dict
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from utils.validators import InputValidator
from utils.fun_progress import CXKProgressContext
from config.constants import BotConstants

logger = logging.getLogger(__name__)


class WalletHandler:
    """Handles wallet analysis commands"""
    
    def __init__(self, bot):
        self.bot = bot
    
    def __getattr__(self, name):
        """Delegate attribute access to bot instance"""
        return getattr(self.bot, name)

    async def portfolio_diagnostic(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /portfolio command to diagnose wallet health"""
        user_id = update.effective_user.id

        if not context.args:
            await update.message.reply_text(
                self.translator.t('wallet_analysis_title', user_id=user_id),
                parse_mode='Markdown'
            )
            return

        # Parse arguments
        args = context.args
        wallet_address = args[0]
        
        # Optional: days parameter (default 365)
        days = 365
        if len(args) > 1:
            try:
                days = int(args[1])
            except ValueError:
                await update.message.reply_text(
                    self.translator.t('error_invalid_days', user_id=user_id)
                )
                return

        logger.info(f"Portfolio diagnostic requested for wallet: {wallet_address[:8]}...")

        try:
            # Fetch wallet holdings (offload to thread)
            await update.message.reply_text(
                self.translator.t('wallet_fetching_data', user_id=user_id)
            )
            
            holdings = await asyncio.to_thread(self.wallet_fetcher.get_wallet_holdings, wallet_address)
            
            if not holdings:
                await update.message.reply_text(
                    self.translator.t('wallet_no_holdings', user_id=user_id)
                )
                return

            # Run diagnostic
            diagnostic = self.diagnostic_service.diagnose_portfolio(holdings)
            
            # Format and send report
            report = self.diagnostic_service.format_diagnostic_report(diagnostic, user_id)
            
            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(
                report,
                parse_mode='Markdown',
                reply_markup=keyboard
            )
            
            logger.info(f"Portfolio diagnostic completed for user {user_id}")

        except Exception as e:
            logger.error(f"Portfolio diagnostic error: {e}", exc_info=True)
            await update.message.reply_text(
                self.translator.t('wallet_analysis_failed', user_id=user_id, error=str(e))
            )


    async def analyze_wallet(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /wallet command to analyze wallet holdings"""
        user_id = update.effective_user.id

        if not context.args:
            await update.message.reply_text(
                self.translator.t('wallet_analysis_title', user_id=user_id),
                parse_mode='Markdown'
            )
            return

        # Parse arguments
        args = context.args
        if len(args) < 2:
            # Try to detect chain from address or default to ethereum
            address = args[0]
            chain = 'ethereum'
        else:
            address = args[0]
            chain = args[1].lower()

        # Validate inputs
        address = InputValidator.sanitize_address(address)
        
        # Validate chain
        is_valid, error_msg = InputValidator.validate_chain(chain)
        if not is_valid:
            await update.message.reply_text(
                f"❌ {error_msg}",
                reply_markup=self._back_menu_keyboard(user_id)
            )
            return
        
        # Validate address format
        is_valid, error_msg = InputValidator.validate_wallet_address(address, chain)
        if not is_valid:
            await update.message.reply_text(
                f"❌ {error_msg}",
                reply_markup=self._back_menu_keyboard(user_id)
            )
            return

        try:
            # Log with masked address for security
            masked_addr = InputValidator.mask_address(address)
            logger.info(f"Analyzing wallet {masked_addr} on {chain}")
            
            # 使用蔡徐坤进度条
            async with CXKProgressContext(update, f"正在分析钱包 {masked_addr}...") as progress:
                await progress.update(20, "正在获取链上数据...")
                # Fetch wallet holdings (offload blocking I/O to thread)
                holdings = await asyncio.to_thread(self.wallet_fetcher.get_wallet_holdings, address, chain)
                
                if not holdings:
                    await update.message.reply_text(
                        self.translator.t('wallet_no_holdings', user_id=user_id)
                    )
                    return

                await progress.update(80, "正在生成报告...")
                # Format report in thread to avoid blocking
                report = await asyncio.to_thread(
                    self.wallet_fetcher.format_holdings_report,
                    holdings, user_id, self.translator
                )
            
            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(report, parse_mode='Markdown', reply_markup=keyboard)

            # Store session data for optimization
            symbols = list(holdings.keys())
            if len(symbols) >= BotConstants.MIN_OPTIMIZE_COINS:
                self._store_session(user_id, {
                    'symbols': symbols,
                    'holdings': holdings,
                    'source': 'wallet',
                    'address': address,
                    'chain': chain
                })

                # Show optimization option
                keyboard = [
                    [
                        InlineKeyboardButton(
                            self.translator.t('wallet_optimize_button', user_id=user_id),
                            callback_data="optimize_wallet"
                        )
                    ]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    self.translator.t('wallet_optimize_tip', user_id=user_id),
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )
            else:
                await update.message.reply_text(
                    self.translator.t(
                        'wallet_min_tokens_error',
                        user_id=user_id,
                        min_count=BotConstants.MIN_OPTIMIZE_COINS,
                        current_count=len(symbols)
                    )
                )

        except ValueError as e:
            await update.message.reply_text(
                self.translator.t('wallet_error_invalid_address', user_id=user_id, error=str(e))
            )
        except Exception as e:
            logger.error(f"Wallet analysis error: {e}", exc_info=True)
            error_msg = self.translator.t('wallet_error_analysis_failed', user_id=user_id, error=str(e))
            try:
                await update.message.reply_text(error_msg)
            except Exception:
                # If reply_text fails, try sending via context.bot
                try:
                    await context.bot.send_message(chat_id=user_id, text=error_msg)
                except Exception:
                    logger.error(f"Failed to send error message to user {user_id}")

    # =========================================================================
    # Layer 2: Dynamic Rebalancing (/rebalance)
    # =========================================================================

    async def rebalance_portfolio(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /rebalance command
        Generates Conservative / Balanced / Aggressive portfolio strategies
        with market state filtering.
        """
        user_id = update.effective_user.id

        if not context.args:
            await update.message.reply_text(
                self.translator.t('rebalance_title', user_id=user_id),
                parse_mode='Markdown'
            )
            return

        args = context.args
        address = args[0]
        chain = args[1].lower() if len(args) > 1 else 'ethereum'

        logger.info(f"Rebalance requested for wallet: {address[:8]}... on {chain}")

        try:
            # Step 1: Fetch wallet holdings (offload to thread)
            await update.message.reply_text(
                self.translator.t('rebalance_fetching', user_id=user_id)
            )
            holdings = await asyncio.to_thread(self.wallet_fetcher.get_wallet_holdings, address, chain)

            if not holdings:
                await update.message.reply_text(
                    self.translator.t('rebalance_no_holdings', user_id=user_id)
                )
                return

            symbols = list(holdings.keys())
            total_value = sum(holdings.values())

            # Step 2: Detect market state (Layer 3 integration, offload to thread)
            market_state = None
            try:
                state = await asyncio.to_thread(self.market_detector.detect_market_state)
                market_state = state.regime
                logger.info(f"Market state for rebalance: {state.regime} (confidence: {state.confidence:.0f}%)")
            except Exception as e:
                logger.warning(f"Market state detection failed, using neutral: {e}")
                market_state = 'neutral'

            # Step 3: Fetch historical price data
            await update.message.reply_text(
                self.translator.t('rebalance_analyzing', user_id=user_id)
            )
            prices_df = self.data_fetcher.fetch_historical_prices(symbols, days=180)
            returns_df = self.data_fetcher.calculate_returns(prices_df)

            # Step 4: Generate 3 strategies
            result = self.strategy_service.generate_strategies(
                holdings=holdings,
                prices_df=prices_df,
                returns_df=returns_df,
                market_state=market_state,
            )

            # Step 5: Format and send report
            report = self.strategy_service.format_rebalance_report(result, user_id, self.translator)

            # Add current holdings summary
            report += "\n\n" + self.translator.t('current_holdings', user_id=user_id) + "\n"
            for symbol, value in sorted(holdings.items(), key=lambda x: x[1], reverse=True):
                pct = (value / total_value * 100) if total_value > 0 else 0
                report += f"  • {symbol}: ${value:,.2f} ({pct:.1f}%)\n"

            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(report, parse_mode='Markdown', reply_markup=keyboard)

            # Store session data
            self._store_session(user_id, {
                'symbols': symbols,
                'holdings': holdings,
                'source': 'rebalance',
                'address': address,
                'chain': chain,
                'market_state': market_state,
            })

            logger.info(f"Rebalance completed for user {user_id}: {len(symbols)} assets, market={market_state}")

        except Exception as e:
            logger.error(f"Rebalance error: {e}", exc_info=True)
            await update.message.reply_text(
                self.translator.t('rebalance_failed', user_id=user_id, error=str(e))
            )

    # =========================================================================
    # Layer 3: Market State Analysis (/market)
    # =========================================================================

