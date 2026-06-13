"""Callback query handlers"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from config.constants import BotConstants
from services.visualizer import PortfolioVisualizer

logger = logging.getLogger(__name__)


class CallbackHandler:
    """Handles inline button callbacks"""
    
    def __init__(self, bot):
        self.bot = bot
    
    def __getattr__(self, name):
        """Delegate attribute access to bot instance"""
        return getattr(self.bot, name)

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard button clicks - routes all menu and action buttons"""
        query = update.callback_query
        await query.answer()

        user_id = query.from_user.id
        action = query.data

        try:
            # =================================================================
            # Back to Menu
            # =================================================================
            if action == BotConstants.CALLBACK_MENU:
                title = self.translator.t('menu_title', user_id=user_id)
                keyboard = self._build_main_menu(user_id)
                await query.edit_message_text(
                    title, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            # =================================================================
            # Layer 3: Market State - prompt for symbols input
            # =================================================================
            if action == BotConstants.CALLBACK_MARKET:
                context.user_data['awaiting_input'] = 'market'
                msg = self.translator.t('prompt_market_symbols', user_id=user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    msg, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            # =================================================================
            # Layer 4: Opportunity Alerts (standalone, no input needed)
            # =================================================================
            if action == BotConstants.CALLBACK_ALERTS:
                scan_count = len(self.opportunity_scanner.SCAN_ASSETS)
                await query.edit_message_text(
                    self.translator.t('alerts_scanning', user_id=user_id, count=scan_count)
                )
                formatted = await self.bot.market_handler._run_opportunity_scan(user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    formatted, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            # =================================================================
            # Buttons that need user input - prompt then await text
            # =================================================================
            if action == BotConstants.CALLBACK_WALLET:
                context.user_data['awaiting_input'] = 'wallet'
                msg = self.translator.t('prompt_wallet_address', user_id=user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    msg, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            if action == BotConstants.CALLBACK_PORTFOLIO:
                context.user_data['awaiting_input'] = 'portfolio'
                msg = self.translator.t('prompt_portfolio_address', user_id=user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    msg, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            if action == BotConstants.CALLBACK_REBALANCE:
                context.user_data['awaiting_input'] = 'rebalance'
                msg = self.translator.t('prompt_rebalance_address', user_id=user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    msg, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            if action == BotConstants.CALLBACK_OPTIMIZE:
                context.user_data['awaiting_input'] = 'optimize'
                msg = self.translator.t('prompt_optimize_symbols', user_id=user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    msg, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            if action == BotConstants.CALLBACK_PRICES:
                context.user_data['awaiting_input'] = 'prices'
                msg = self.translator.t('prompt_prices_symbols', user_id=user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    msg, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            # =================================================================
            # Coins list (standalone)
            # =================================================================
            if action == BotConstants.CALLBACK_COINS:
                message = self._build_coins_text(user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    message, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            # =================================================================
            # Help (standalone)
            # =================================================================
            if action == BotConstants.CALLBACK_HELP:
                msg = self.translator.t('help_extended', user_id=user_id)
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    msg, parse_mode='Markdown', reply_markup=keyboard
                )
                return

            # =================================================================
            # Language selection
            # =================================================================
            if action == BotConstants.CALLBACK_LANG:
                keyboard = InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton(
                            self.translator.t('btn_lang_en', user_id=user_id),
                            callback_data=BotConstants.CALLBACK_LANG_EN
                        ),
                        InlineKeyboardButton(
                            self.translator.t('btn_lang_zh', user_id=user_id),
                            callback_data=BotConstants.CALLBACK_LANG_ZH
                        ),
                    ],
                    [
                        InlineKeyboardButton(
                            self.translator.t('btn_back_menu', user_id=user_id),
                            callback_data=BotConstants.CALLBACK_MENU
                        )
                    ]
                ])
                await query.edit_message_text(
                    "🌐 Select language / 选择语言:",
                    reply_markup=keyboard
                )
                return

            if action == BotConstants.CALLBACK_LANG_EN:
                self.translator.set_user_language(user_id, 'en')
                self.language_store.set_language(user_id, 'en')
                msg = "✅ Language set to English"
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(msg, reply_markup=keyboard)
                return

            if action == BotConstants.CALLBACK_LANG_ZH:
                self.translator.set_user_language(user_id, 'zh')
                self.language_store.set_language(user_id, 'zh')
                msg = "✅ 语言已切换为中文"
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(msg, reply_markup=keyboard)
                return

            # =================================================================
            # Existing optimization result buttons (require session)
            # =================================================================
            session = self._get_session(user_id)
            if not session:
                await query.edit_message_text(
                    self.translator.t('session_expired', user_id=user_id)
                )
                return

            # Wallet optimization from wallet analysis
            if action == "optimize_wallet":
                if 'symbols' not in session or 'holdings' not in session:
                    await query.edit_message_text(
                        self.translator.t('session_expired', user_id=user_id)
                    )
                    return
                symbols = session['symbols']
                holdings = session['holdings']
                await query.edit_message_text("Starting wallet-based optimization...")
                await self.bot.portfolio_handler._optimize_from_wallet(update, context, symbols, holdings, callback_query=query)
                return

            # Optimization result detail buttons (require optimizer in session)
            if 'optimizer' not in session:
                await query.edit_message_text(
                    self.translator.t('session_expired', user_id=user_id)
                )
                return

            optimizer = session['optimizer']

            if action == BotConstants.CALLBACK_RISK:
                await self._show_risk_analysis(query, optimizer, user_id)
            elif action == BotConstants.CALLBACK_CORRELATION:
                await self._show_correlation_details(query, optimizer, user_id)
            elif action == BotConstants.CALLBACK_FRONTIER:
                await query.edit_message_text(
                    self.translator.t('generating_frontier_chart', user_id=user_id)
                )
                returns_df = session['returns_df']
                frontier = optimizer.efficient_frontier()
                min_vol = optimizer.minimize_volatility()
                max_sharpe = optimizer.maximize_sharpe_ratio()
                visualizer = PortfolioVisualizer()
                frontier_img = visualizer.plot_efficient_frontier(frontier, min_vol, max_sharpe)
                await context.bot.send_photo(
                    chat_id=query.message.chat.id,
                    photo=frontier_img,
                    caption=self.translator.t('frontier_caption', user_id=user_id)
                )
                # Restore message
                restore_text = self.translator.t('optimization_complete', user_id=user_id)
                restore_text += "\n\n" + self.translator.t('view_buttons_hint', user_id=user_id)
                kb = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    restore_text, parse_mode='Markdown', reply_markup=kb
                )
            elif action == BotConstants.CALLBACK_ALLOCATIONS:
                await query.edit_message_text(
                    self.translator.t('generating_allocation_chart', user_id=user_id)
                )
                max_sharpe = optimizer.maximize_sharpe_ratio()
                visualizer = PortfolioVisualizer()
                alloc_img = visualizer.plot_portfolio_allocation(max_sharpe['weights'])
                await context.bot.send_photo(
                    chat_id=query.message.chat.id,
                    photo=alloc_img,
                    caption=self.translator.t(
                        'allocation_caption', user_id=user_id,
                        portfolio_type=max_sharpe['type']
                    )
                )
                restore_text = self.translator.t('optimization_complete', user_id=user_id)
                restore_text += "\n\n" + self.translator.t('view_buttons_hint', user_id=user_id)
                kb = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    restore_text, parse_mode='Markdown', reply_markup=kb
                )

        except Exception as e:
            logger.error(f"Button callback error: {e}", exc_info=True)
            try:
                keyboard = self._back_menu_keyboard(user_id)
                await query.edit_message_text(
                    self.translator.t('error_occurred', user_id=user_id, error=str(e)),
                    reply_markup=keyboard
                )
            except Exception:
                logger.error("Failed to send error message")


    async def _show_risk_analysis(self, query, optimizer, user_id):
        """Show detailed risk metrics"""
        import numpy as np

        # Get max sharpe portfolio weights
        max_sharpe = optimizer.maximize_sharpe_ratio()
        weights = np.array(list(max_sharpe['weights'].values()))

        risk_metrics = optimizer.calculate_risk_metrics(weights)

        text = self.translator.t(
            'risk_analysis_title',
            user_id=user_id,
            portfolio_type=max_sharpe['type']
        )

        text += self.translator.t('performance_metrics', user_id=user_id)
        text += (
            f"{self.translator.t('metric_annualized_return', user_id=user_id)}: "
            f"{risk_metrics['annualized_return']:.2%}\n"
            f"{self.translator.t('metric_annualized_volatility', user_id=user_id)}: "
            f"{risk_metrics['annualized_volatility']:.2%}\n"
            f"{self.translator.t('metric_sharpe_ratio', user_id=user_id)}: "
            f"{max_sharpe['sharpe_ratio']:.2f}\n\n"
        )

        text += self.translator.t('risk_metrics_title', user_id=user_id)
        text += (
            f"{self.translator.t('metric_daily_var', user_id=user_id)}: "
            f"{risk_metrics['daily_var_95']:.2%}\n"
            f"{self.translator.t('metric_daily_cvar', user_id=user_id)}: "
            f"{risk_metrics['daily_cvar_95']:.2%}\n"
            f"{self.translator.t('metric_max_drawdown', user_id=user_id)}: "
            f"{risk_metrics['max_drawdown']:.2%}\n\n"
        )

        text += self.translator.t('distribution_title', user_id=user_id)
        text += (
            f"{self.translator.t('metric_skewness', user_id=user_id)}: "
            f"{risk_metrics['skewness']:.2f}\n"
            f"{self.translator.t('metric_kurtosis', user_id=user_id)}: "
            f"{risk_metrics['kurtosis']:.2f}\n\n"
        )

        text += self.translator.t('var_explanation', user_id=user_id)

        await query.edit_message_text(text, parse_mode='Markdown')


    async def _show_correlation_details(self, query, optimizer, user_id):
        """Show correlation details"""
        corr_matrix = optimizer.correlation_matrix()

        text = self.translator.t('correlation_matrix_title', user_id=user_id)
        text += self.translator.t('correlation_explanation', user_id=user_id)

        # Find most and least correlated pairs
        assets = corr_matrix.columns.tolist()
        correlations = []

        for i in range(len(assets)):
            for j in range(i+1, len(assets)):
                corr_value = corr_matrix.iloc[i, j]
                correlations.append((assets[i], assets[j], corr_value))

        # Sort by absolute correlation
        correlations.sort(key=lambda x: abs(x[2]), reverse=True)

        text += self.translator.t('highest_correlations', user_id=user_id)
        for asset1, asset2, corr in correlations[:3]:
            text += f"• {asset1} - {asset2}: {corr:.2f}\n"

        text += "\n" + self.translator.t('lowest_correlations', user_id=user_id)
        for asset1, asset2, corr in correlations[-3:]:
            text += f"• {asset1} - {asset2}: {corr:.2f}\n"

        text += "\n" + self.translator.t('diversification_note', user_id=user_id)

        await query.edit_message_text(text, parse_mode='Markdown')



