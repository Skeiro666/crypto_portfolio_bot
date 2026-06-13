"""Market analysis handlers"""

import asyncio
import logging
from telegram import Update, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from utils.fun_progress import CXKProgressContext

logger = logging.getLogger(__name__)


class MarketHandler:
    """Handles market analysis commands"""
    
    def __init__(self, bot):
        self.bot = bot
    
    def __getattr__(self, name):
        """Delegate attribute access to bot instance"""
        return getattr(self.bot, name)

    async def market_analysis(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /market command
        Accepts optional symbol args. Default: BTC ETH.
        Example: /market BTC ETH SOL AVAX
        """
        user_id = update.effective_user.id

        # If no args, prompt for input
        if not context.args:
            prompt = self.translator.t('prompt_market_symbols', user_id=user_id)
            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(prompt, parse_mode='Markdown', reply_markup=keyboard)
            return

        symbols = [arg.upper() for arg in context.args]
        logger.info(f"Market analysis requested by user {user_id} for: {symbols}")

        try:
            # 使用进度条
            async with CXKProgressContext(update, "正在分析市场...") as progress:
                await progress.update(20, "正在获取市场数据...")
                # Run market state detection with user-specified symbols (offload to thread)
                state = await asyncio.to_thread(self.market_detector.detect_market_state, symbols)
                
                await progress.update(80, "正在生成报告...")
                # Format report in thread to avoid blocking
                report = await asyncio.to_thread(self.market_detector.format_market_report, state)

            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(report, parse_mode='Markdown', reply_markup=keyboard)

            logger.info(
                f"Market analysis completed: regime={state.regime}, "
                f"confidence={state.confidence:.0f}%, risk_score={state.risk_score:.0f}"
            )

        except Exception as e:
            logger.error(f"Market analysis error: {e}", exc_info=True)
            await update.message.reply_text(
                self.translator.t('market_failed', user_id=user_id, error=str(e))
            )

    # =========================================================================
    # Layer 4: Opportunity Alerts (/alerts)
    # =========================================================================

    async def _run_opportunity_scan(self, user_id: int) -> str:
        """Run opportunity scan and return formatted results"""
        # Detect current market state
        market_state = await asyncio.to_thread(
            self.market_detector.detect_market_state,
            list(self.opportunity_scanner.SCAN_ASSETS)[:5]  # Use first 5 for quick detection
        )
        
        # Run opportunity scan
        report = await asyncio.to_thread(
            self.opportunity_scanner.scan_opportunities,
            market_state.regime
        )
        
        # Format the report
        return self.opportunity_scanner.format_opportunity_report(report)


    async def opportunity_alerts(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /alerts command
        Scans multiple crypto assets for momentum breakouts,
        volatility compression, mean reversion, and correlation shifts.
        """
        user_id = update.effective_user.id
        logger.info(f"Opportunity scan requested by user {user_id}")

        try:
            scan_count = len(self.opportunity_scanner.SCAN_ASSETS)
            
            # 使用蔡徐坤进度条
            async with CXKProgressContext(update, f"正在扫描 {scan_count} 个资产...") as progress:
                await progress.update(10, "正在检测市场状态...")
                # Detect current market state
                market_state = await asyncio.to_thread(
                    self.market_detector.detect_market_state,
                    list(self.opportunity_scanner.SCAN_ASSETS)[:5]
                )
                
                await progress.update(50, "正在扫描机会...")
                # Run opportunity scan
                report = await asyncio.to_thread(
                    self.opportunity_scanner.scan_opportunities,
                    market_state.regime
                )
                
                await progress.update(90, "正在生成报告...")
                # Format report in thread to avoid blocking
                formatted = await asyncio.to_thread(
                    self.opportunity_scanner.format_opportunity_report,
                    report
                )

            keyboard = self._back_menu_keyboard(user_id)
            await update.message.reply_text(formatted, parse_mode='Markdown', reply_markup=keyboard)

        except Exception as e:
            logger.error(f"Opportunity scan error: {e}", exc_info=True)
            await update.message.reply_text(
                self.translator.t('alerts_failed', user_id=user_id, error=str(e))
            )


