"""Portfolio optimization handlers"""

import asyncio
import logging
from typing import Dict, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from config.constants import BotConstants, PortfolioConstants
from services.optimizer import PortfolioOptimizer
from services.visualizer import PortfolioVisualizer
from services.ensemble_strategy import EnsembleStrategyService

logger = logging.getLogger(__name__)


class PortfolioHandler:
    """Handles portfolio optimization commands"""
    
    def __init__(self, bot):
        self.bot = bot
    
    def __getattr__(self, name):
        """Delegate attribute access to bot instance"""
        return getattr(self.bot, name)

    async def optimize_portfolio(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /optimize command or wallet optimization"""
        user_id = update.effective_user.id

        # Check if this is a wallet-based optimization
        session = self._get_session(user_id)
        if session and session.get('source') == 'wallet':
            symbols = session['symbols']
            holdings = session['holdings']
            await self._optimize_from_wallet(update, context, symbols, holdings)
            return

        # Regular optimization from command line
        # Validate input
        if not context.args or len(context.args) < BotConstants.MIN_OPTIMIZE_COINS:
            await update.message.reply_text(
                self.translator.t('error_min_coins', user_id=user_id),
                parse_mode='Markdown'
            )
            return

        symbols = [arg.upper() for arg in context.args]

        # Validate symbols using unified validator
        is_valid, error_msg = InputValidator.validate_crypto_symbols(symbols)
        if not is_valid:
            await update.message.reply_text(
                f"❌ {error_msg}",
                reply_markup=self._back_menu_keyboard(user_id)
            )
            return

        if len(symbols) > BotConstants.MAX_OPTIMIZE_COINS:
            await update.message.reply_text(
                self.translator.t('error_max_coins', user_id=user_id)
            )
            return

        # Validate symbols against supported list
        supported = self.data_fetcher.get_supported_coins()
        invalid = [s for s in symbols if s not in supported]
        if invalid:
            await update.message.reply_text(
                self.translator.t(
                    'error_invalid_symbols',
                    user_id=user_id,
                    symbols=', '.join(invalid)
                )
            )
            return

        # Fetch data message
        await update.message.reply_text(
            self.translator.t(
                'fetching_data',
                user_id=user_id,
                symbols=', '.join(symbols)
            )
        )

        try:
            # Fetch historical data (offload to thread)
            prices_df = await asyncio.to_thread(
                self.data_fetcher.fetch_historical_prices,
                symbols,
                days=PortfolioConstants.ANNUALIZATION_FACTOR
            )
            returns_df = await asyncio.to_thread(
                self.data_fetcher.calculate_returns,
                prices_df
            )

            # Create optimizer
            optimizer = PortfolioOptimizer(returns_df)

            # Store session data
            self._store_session(user_id, {
                'symbols': symbols,
                'optimizer': optimizer,
                'returns_df': returns_df,
                'prices_df': prices_df
            })

            # Run optimizations
            await update.message.reply_text(
                self.translator.t('running_optimization', user_id=user_id)
            )

            # Run optimization calculations in thread
            min_vol = await asyncio.to_thread(optimizer.minimize_volatility)
            max_sharpe = await asyncio.to_thread(optimizer.maximize_sharpe_ratio)
            
            # Run ensemble strategy (multi-model fusion)
            ensemble_service = EnsembleStrategyService()
            ensemble_result = await asyncio.to_thread(
                ensemble_service.generate_ensemble_strategy,
                returns_df, optimizer
            )

            # Format results (offload to thread)
            result_text = await asyncio.to_thread(
                self._format_optimization_results,
                min_vol, max_sharpe, user_id,
                ensemble_result=ensemble_result
            )

            # Create inline keyboard for options
            keyboard = [
                [
                    InlineKeyboardButton(
                        self.translator.t('button_view_frontier', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_FRONTIER
                    ),
                    InlineKeyboardButton(
                        self.translator.t('button_view_allocations', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_ALLOCATIONS
                    )
                ],
                [
                    InlineKeyboardButton(
                        self.translator.t('button_risk_analysis', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_RISK
                    ),
                    InlineKeyboardButton(
                        self.translator.t('button_correlation', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_CORRELATION
                    )
                ],
                [
                    InlineKeyboardButton(
                        self.translator.t('btn_back_menu', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_MENU
                    )
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(
                result_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

            # Generate and send charts
            await self._send_charts(update, context, optimizer, min_vol, max_sharpe)

        except Exception as e:
            logger.error(f"Optimization error: {e}", exc_info=True)
            await update.message.reply_text(
                self.translator.t('error_occurred', user_id=user_id, error=str(e))
            )


    def _optimize_single_window(
        self,
        symbols: list,
        window_name: str,
        days: int
    ) -> Optional[dict]:
        """Run optimization for a single time window.
        
        Args:
            symbols: List of token symbols
            window_name: Name of the time window
            days: Number of days for historical data
            
        Returns:
            Dictionary with optimization results or None if failed
        """
        try:
            # Fetch data for this time window
            prices_df_temp = self.data_fetcher.fetch_historical_prices(
                symbols,
                days=days
            )
            
            # Skip if not enough data
            if len(prices_df_temp) < max(2, days // 2):
                logger.warning(f"Skipping {window_name}: Insufficient data ({len(prices_df_temp)} days)")
                return None
            
            returns_df_temp = self.data_fetcher.calculate_returns(prices_df_temp)
            
            # Create optimizer
            optimizer_temp = PortfolioOptimizer(returns_df_temp)
            
            # Run optimization
            max_sharpe_temp = optimizer_temp.maximize_sharpe_ratio()
            min_vol_temp = optimizer_temp.minimize_volatility()
            
            # Calculate expected returns
            mean_returns_temp = returns_df_temp.mean() * 365
            
            logger.info(
                f"{window_name:12s} ({days:3d}d): "
                f"Sharpe={max_sharpe_temp['sharpe_ratio']:6.2f}, "
                f"Return={max_sharpe_temp['return']:7.2%}, "
                f"Vol={max_sharpe_temp['volatility']:6.2%}"
            )
            
            return {
                'window': window_name,
                'days': days,
                'sharpe': max_sharpe_temp['sharpe_ratio'],
                'return': max_sharpe_temp['return'],
                'volatility': max_sharpe_temp['volatility'],
                'weights': max_sharpe_temp['weights'],
                'mean_returns': mean_returns_temp.to_dict(),
                'optimizer': optimizer_temp,
                'returns_df': returns_df_temp,
                'prices_df': prices_df_temp,
                'max_sharpe': max_sharpe_temp,
                'min_vol': min_vol_temp
            }
            
        except Exception as e:
            logger.warning(f"Failed to optimize with {window_name} ({days}d): {e}")
            return None


    async def _optimize_from_wallet(self, update, context, symbols: list, holdings: Dict[str, float], callback_query=None):
        """Optimize portfolio based on wallet holdings
        
        Args:
            update: Update object
            context: Context object
            symbols: List of token symbols
            holdings: Dict of token holdings
            callback_query: Optional callback query (if called from button click)
        """
        user_id = update.effective_user.id

        try:
            # Use callback_query if available, otherwise use update.message
            if callback_query:
                await callback_query.edit_message_text(
                    self.translator.t('wallet_optimizing', user_id=user_id, tokens=', '.join(symbols))
                )
            else:
                await update.message.reply_text(
                    self.translator.t('wallet_optimizing', user_id=user_id, tokens=', '.join(symbols))
                )

            # Fetch historical data for the tokens in wallet
            # Test multiple time windows and select the most STABLE one
            # Reduced to 3 key windows for efficiency
            time_windows = {
                '1 Month': 30,
                '3 Months': 90,
                '1 Year': 365
            }
            
            logger.info(f"Running parallel optimization for {len(time_windows)} time windows...")
            
            # Run all time windows in parallel
            tasks = [
                asyncio.to_thread(self._optimize_single_window, symbols, window_name, days)
                for window_name, days in time_windows.items()
            ]
            
            # Execute in parallel and collect results
            results = await asyncio.gather(*tasks)
            window_results = [r for r in results if r is not None]
            
            if not window_results:
                raise Exception("All time windows failed. Please try again later.")
            
            # Select the MOST STABLE window using a scoring system
            # Criteria:
            # 1. Prefer longer time windows (more data = more reliable)
            # 2. Prefer positive Sharpe ratio
            # 3. Penalize extremely high volatility (>60% annualized)
            # 4. Penalize extreme asset concentration (>90% in one asset)
            
            def calculate_stability_score(result):
                """Calculate stability score for a time window result"""
                score = 0.0
                
                # Factor 1: Time window length (longer is more stable)
                # 1 day = 0 points, 365 days = 40 points
                time_score = (result['days'] / 365) * 40
                score += time_score
                
                # Factor 2: Sharpe ratio quality
                if result['sharpe'] > 2.0:
                    score += 30  # Excellent
                elif result['sharpe'] > 1.0:
                    score += 20  # Good
                elif result['sharpe'] > 0.5:
                    score += 10  # Acceptable
                elif result['sharpe'] > 0:
                    score += 5   # Barely positive
                else:
                    score -= 10  # Negative Sharpe
                
                # Factor 3: Volatility penalty (too volatile = risky)
                vol = result['volatility']
                if vol > 0.80:  # >80% annualized volatility
                    score -= 30  # Severe penalty
                elif vol > 0.60:  # >60%
                    score -= 15  # Moderate penalty
                elif vol > 0.40:  # >40%
                    score -= 5   # Light penalty
                
                # Factor 4: Asset concentration penalty (diversification bonus)
                max_weight = max(result['weights'].values())
                if max_weight > 0.95:  # >95% in one asset
                    score -= 25  # Severe penalty - not diversified
                elif max_weight > 0.80:  # >80%
                    score -= 10  # Moderate penalty
                elif max_weight > 0.60:  # >60%
                    score -= 3   # Light penalty
                
                return score
            
            # Calculate scores for all windows
            scored_results = []
            for result in window_results:
                score = calculate_stability_score(result)
                scored_results.append((score, result))
                logger.info(
                    f"{result['window']:12s} -> Stability Score: {score:6.1f} "
                    f"(Time={result['days']/365*40:.0f}, Sharpe={'+' if result['sharpe']>0 else ''}{result['sharpe']:.2f}, "
                    f"Vol Penalty={-30 if result['volatility']>0.80 else -15 if result['volatility']>0.60 else -5 if result['volatility']>0.40 else 0}, "
                    f"Concentration Penalty={-25 if max(result['weights'].values())>0.95 else -10 if max(result['weights'].values())>0.80 else -3 if max(result['weights'].values())>0.60 else 0})"
                )
            
            # Sort by stability score (descending)
            scored_results.sort(key=lambda x: x[0], reverse=True)
            
            # Select the best result
            best_score, best_result = scored_results[0]
            best_days = best_result['days']
            
            logger.info(f"\n✅ Selected MOST STABLE time window: {best_result['window']} ({best_days} days)")
            logger.info(f"   Stability Score: {best_score:.1f}")
            logger.info(f"   Sharpe Ratio: {best_result['sharpe']:.2f}")
            logger.info(f"   Volatility: {best_result['volatility']:.2%}")
            logger.info(f"   Max Weight: {max(best_result['weights'].values()):.0%}")
            
            # Log expected returns for the best window
            logger.info(f"\nExpected annualized returns ({best_result['window']}):")
            for symbol, ret in best_result['mean_returns'].items():
                logger.info(f"  {symbol}: {ret:.2%}")
            
            # Check if all assets have negative returns
            if all(ret < 0 for ret in best_result['mean_returns'].values()):
                logger.warning("⚠️ All assets show negative returns! This may indicate a bear market period.")
            
            # Use the best optimizer and data
            optimizer = best_result['optimizer']
            returns_df = best_result['returns_df']
            prices_df = best_result['prices_df']
            min_vol = best_result['min_vol']
            max_sharpe = best_result['max_sharpe']

            # Store session data
            self.user_sessions[user_id]['optimizer'] = optimizer
            self.user_sessions[user_id]['returns_df'] = returns_df
            self.user_sessions[user_id]['prices_df'] = prices_df

            # Run optimizations
            if callback_query:
                await callback_query.edit_message_text(
                    self.translator.t('wallet_running_optimization', user_id=user_id)
                )
            else:
                await update.message.reply_text(
                    self.translator.t('wallet_running_optimization', user_id=user_id)
                )

            # Note: min_vol and max_sharpe are already calculated in multi-window comparison above
            # No need to run optimization again

            # Run ensemble strategy (multi-model fusion)
            ensemble_service = EnsembleStrategyService()
            ensemble_result = await asyncio.to_thread(
                ensemble_service.generate_ensemble_strategy,
                returns_df, optimizer
            )

            # Format results with current holdings comparison (offload to thread)
            result_text = await asyncio.to_thread(
                self._format_optimization_results,
                min_vol, max_sharpe, user_id, 
                current_holdings=holdings,
                ensemble_result=ensemble_result,
                returns_df=returns_df
            )
            
            # Add rebalancing orders if we have current holdings and prices (offload to thread)
            if holdings and 'prices_df' in locals():
                rebalance_text = await asyncio.to_thread(
                    self._calculate_rebalancing_orders,
                    holdings,
                    max_sharpe['weights'],
                    prices_df,
                    user_id
                )
                result_text += rebalance_text
            
            # Add current holdings info
            result_text += self.translator.t('wallet_current_holdings', user_id=user_id)
            total_value = sum(holdings.values())
            for symbol, value in sorted(holdings.items(), key=lambda x: x[1], reverse=True):
                percentage = (value / total_value * 100) if total_value > 0 else 0
                result_text += f"• {symbol}: ${value:,.2f} ({percentage:.1f}%)\n"

            # Create inline keyboard for options
            keyboard = [
                [
                    InlineKeyboardButton(
                        self.translator.t('button_view_frontier', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_FRONTIER
                    ),
                    InlineKeyboardButton(
                        self.translator.t('button_view_allocations', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_ALLOCATIONS
                    )
                ],
                [
                    InlineKeyboardButton(
                        self.translator.t('button_risk_analysis', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_RISK
                    ),
                    InlineKeyboardButton(
                        self.translator.t('button_correlation', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_CORRELATION
                    )
                ],
                [
                    InlineKeyboardButton(
                        self.translator.t('btn_back_menu', user_id=user_id),
                        callback_data=BotConstants.CALLBACK_MENU
                    )
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            if callback_query:
                await callback_query.edit_message_text(
                    result_text,
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )
            else:
                await update.message.reply_text(
                    result_text,
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )

            # Generate and send charts
            await self._send_charts(update, context, optimizer, min_vol, max_sharpe, callback_query=callback_query)
            
            # Check for rebalancing alerts (P1 feature)
            wallet_address = self.user_sessions.get(user_id, {}).get('address')
            if holdings and wallet_address:
                await self._check_and_send_rebalancing_alert(
                    update, context, user_id, wallet_address, holdings, max_sharpe['weights']
                )

        except Exception as e:
            logger.error(f"Wallet optimization error: {e}", exc_info=True)
            
            # Detect network-related errors and provide friendly message
            error_str = str(e).lower()
            if any(keyword in error_str for keyword in ['ssl', 'connection', 'timeout', 'network', 'max retries', 'eof']):
                error_msg = "⚠️ 网络连接问题\n\n" \
                           "无法连接到外部API，请检查网络连接后重试。\n" \
                           "如果使用代理，请确保配置正确。"
            else:
                error_msg = str(e)
            
            if callback_query:
                await callback_query.edit_message_text(error_msg)
            else:
                await update.message.reply_text(error_msg)


    def _calculate_rebalancing_orders(
        self,
        current_holdings: Dict[str, float],
        target_weights: Dict[str, float],
        prices_df,
        user_id: int
    ) -> str:
        """Calculate specific rebalancing orders to reach target allocation
        
        Args:
            current_holdings: Current holdings in USD value {symbol: value}
            target_weights: Target portfolio weights {symbol: weight}
            prices_df: Price dataframe for getting latest prices
            
        Returns:
            Formatted text with buy/sell instructions
        """
        total_value = sum(current_holdings.values())
        if total_value == 0:
            return ""
        
        # Get latest prices (last row of prices_df)
        latest_prices = {}
        for symbol in current_holdings.keys():
            if symbol in prices_df.columns:
                latest_prices[symbol] = prices_df[symbol].iloc[-1]
        
        orders = []
        
        for symbol, target_weight in target_weights.items():
            if symbol not in current_holdings and symbol not in latest_prices:
                continue
            
            # Calculate target value and current value
            target_value = total_value * target_weight
            current_value = current_holdings.get(symbol, 0)
            
            # Calculate difference
            diff = target_value - current_value
            
            # Skip small differences (< $5)
            if abs(diff) < 5:
                continue
            
            # Calculate token amount if price is available
            token_amount = ""
            if symbol in latest_prices and latest_prices[symbol] > 0:
                token_qty = abs(diff) / latest_prices[symbol]
                # Format based on token type
                if token_qty >= 1:
                    token_amount = f" ({token_qty:.2f} {symbol})"
                else:
                    token_amount = f" ({token_qty:.4f} {symbol})"
            
            if diff > 0:
                # Need to BUY
                orders.append(f"🛍️ **买入:** ${diff:,.2f}{token_amount}")
            else:
                # Need to SELL
                orders.append(f"🛒 **卖出:** ${abs(diff):,.2f}{token_amount}")
        
        if not orders:
            return "\n✅ " + self.translator.t('rebalancing_no_changes', user_id=user_id) + "\n"
        
        result = self.translator.t('rebalancing_suggestion', user_id=user_id) + "\n"
        result += self.translator.t('rebalancing_instructions', user_id=user_id) + "\n\n"
        result += "\n".join(orders)
        result += "\n" + self.translator.t('rebalancing_note', user_id=user_id) + "\n"
        
        return result


    def _format_optimization_results(
        self,
        min_vol: Dict,
        max_sharpe: Dict,
        user_id: int,
        current_holdings: Dict[str, float] = None,
        ensemble_result=None,
        returns_df=None
    ) -> str:
        """Format optimization results as markdown text"""
        text = self.translator.t('optimization_complete', user_id=user_id)

        # Minimum Volatility Portfolio
        text += self.translator.t('min_volatility_portfolio', user_id=user_id)
        for asset, weight in min_vol['weights'].items():
            if weight > PortfolioConstants.MIN_DISPLAY_WEIGHT:
                text += f"  • {asset}: {weight:.1%}\n"

        text += (
            f"\n{self.translator.t('metric_return', user_id=user_id)}: "
            f"{min_vol['return']:.2%}\n"
            f"{self.translator.t('metric_volatility', user_id=user_id)}: "
            f"{min_vol['volatility']:.2%}\n"
            f"{self.translator.t('metric_sharpe_ratio', user_id=user_id)}: "
            f"{min_vol['sharpe_ratio']:.2f}\n\n"
        )

        # Maximum Sharpe Ratio Portfolio
        text += self.translator.t('max_sharpe_portfolio', user_id=user_id)
        for asset, weight in max_sharpe['weights'].items():
            if weight > PortfolioConstants.MIN_DISPLAY_WEIGHT:
                text += f"  • {asset}: {weight:.1%}\n"

        text += (
            f"\n{self.translator.t('metric_return', user_id=user_id)}: "
            f"{max_sharpe['return']:.2%}\n"
            f"{self.translator.t('metric_volatility', user_id=user_id)}: "
            f"{max_sharpe['volatility']:.2%}\n"
            f"{self.translator.t('metric_sharpe_ratio', user_id=user_id)}: "
            f"{max_sharpe['sharpe_ratio']:.2f}\n\n"
        )

        # Ensemble Strategy (Multi-Model Fusion)
        if ensemble_result:
            state_emoji = {'bull': '🟢', 'bear': '🔴', 'neutral': '🟡'}
            strategy_emoji = {'conservative': '🛡️', 'balanced': '⚖️', 'aggressive': '🚀'}
            
            text += "🌟 **集成策略推荐** (多模型融合)\n"
            text += f"  {state_emoji.get(ensemble_result.market_state, '🔵')} 市场状态: {ensemble_result.market_state}\n"
            text += f"  {strategy_emoji.get(ensemble_result.strategy_type, '📊')} 策略类型: {ensemble_result.strategy_type}\n\n"
            
            text += "  **推荐配置:**\n"
            sorted_weights = sorted(ensemble_result.final_weights.items(), key=lambda x: x[1], reverse=True)
            for asset, weight in sorted_weights:
                if weight > 0.005:
                    text += f"    • {asset}: {weight:.1%}\n"
            
            text += (
                f"\n  预期收益: {ensemble_result.expected_return:+.1%}\n"
                f"  波动率: {ensemble_result.volatility:.1%}\n"
                f"  夏普比率: {ensemble_result.sharpe_ratio:.2f}\n\n"
            )
            
            text += "  **模型贡献:**\n"
            model_names = {
                'mean_variance': '均值方差优化',
                'risk_parity': '风险平价',
                'equal_weight': '等权重'
            }
            for model, weight in ensemble_result.model_contributions.items():
                text += f"    • {model_names.get(model, model)}: {weight:.0%}\n"
            text += "\n"

        # Add concentration risk warning if current holdings provided
        if current_holdings:
            total_value = sum(current_holdings.values())
            if total_value > 0:
                # Find the largest position
                max_asset = max(current_holdings.items(), key=lambda x: x[1])
                max_percentage = (max_asset[1] / total_value) * 100
                
                if max_percentage > 80:
                    text += self.translator.t('concentration_warning', user_id=user_id) + "\n"
                    text += self.translator.t('concentration_risk', user_id=user_id, 
                        asset=max_asset[0], percentage=f"{max_percentage:.1f}") + "\n"
                    text += self.translator.t('concentration_impact', user_id=user_id, 
                        asset=max_asset[0], amount=f"{(total_value * 0.2):,.0f}") + "\n\n"
                
                text += self.translator.t('suggestions', user_id=user_id) + "\n"
                text += self.translator.t('suggestion_diversify', user_id=user_id) + "\n"
                text += self.translator.t('suggestion_reserve', user_id=user_id) + "\n"
                text += self.translator.t('suggestion_disclaimer', user_id=user_id) + "\n\n"
        
        # Add expansion recommendations
        if current_holdings and returns_df is not None:
            ensemble_service = EnsembleStrategyService()
            recommendations = ensemble_service.suggest_expansion_coins(
                current_holdings, returns_df, max_recommendations=3
            )
            
            if recommendations:
                text += "\n✨ **扩展投资建议**\n\n"
                type_labels = {
                    'bluechip': '💎 蓝筹币',
                    'growth': '📈 成长型',
                    'high_potential': '🚀 高潜力'
                }
                
                for rec in recommendations:
                    text += f"**{rec['symbol']}** ({rec['name']})\n"
                    text += f"  • 类型: {type_labels[rec['type']]}\n"
                    text += f"  • 与当前持仓相关性: {rec['correlation']:.2f}\n"
                    text += f"  • 建议配置: {rec['suggested_weight']:.1%}\n\n"
                
                text += "💡 这些代币与您当前持仓相关性较低，可以有效分散风险。\n\n"

        text += self.translator.t('view_buttons_hint', user_id=user_id)

        return text


    async def _check_and_send_rebalancing_alert(
        self,
        update,
        context,
        user_id: int,
        wallet_address: str,
        current_holdings: Dict[str, float],
        target_weights: Dict[str, float]
    ):
        """Check if rebalancing alert should be sent and send it
        
        Args:
            update: Telegram update object
            context: Telegram context
            user_id: User ID
            wallet_address: Wallet address
            current_holdings: Current holdings in USD value
            target_weights: Target portfolio weights
        """
        try:
            # Check if we should send alert (rate limiting)
            if not self.alert_service.should_send_alert(user_id, wallet_address):
                logger.info(f"Skipping alert for user {user_id}: rate limit")
                return
            
            # Check if rebalancing is needed
            alert = self.alert_service.check_rebalancing_needed(
                current_holdings, target_weights
            )
            
            if alert:
                # Set user info in alert
                alert.user_id = user_id
                alert.wallet_address = wallet_address
                
                # Format message
                alert_message = self.alert_service.format_alert_message(alert)
                
                # Send alert as a separate message
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text=alert_message,
                    parse_mode=None
                )
                
                # Record that alert was sent
                self.alert_service.record_alert_sent(user_id, wallet_address)
                
                logger.info(
                    f"Rebalancing alert sent to user {user_id}: "
                    f"max_deviation={alert.max_deviation:.1%}"
                )
            else:
                logger.info(f"No rebalancing needed for user {user_id}")
                
        except Exception as e:
            logger.error(f"Error checking rebalancing alert: {e}", exc_info=True)
            # Don't fail the main flow if alert check fails


    async def _send_charts(self, update, context, optimizer, min_vol, max_sharpe, callback_query=None):
        """Generate and send visualization charts
        
        Args:
            callback_query: Optional callback query (if called from button click)
        """
        user_id = update.effective_user.id
        visualizer = PortfolioVisualizer()

        try:
            # Calculate efficient frontier
            frontier = optimizer.efficient_frontier(
                n_points=PortfolioConstants.DEFAULT_FRONTIER_POINTS
            )

            # Plot efficient frontier - Send as new message, don't edit original
            if not callback_query:
                await update.message.reply_text(
                    self.translator.t('generating_frontier_chart', user_id=user_id)
                )
            # If called from button, skip the loading message to preserve original report
            
            frontier_img = visualizer.plot_efficient_frontier(
                frontier, min_vol, max_sharpe
            )
            await context.bot.send_photo(
                chat_id=update.effective_chat.id,
                photo=frontier_img,
                caption=self.translator.t('frontier_caption', user_id=user_id)
            )

            # Plot allocations for max sharpe portfolio - Send as new message
            if not callback_query:
                await update.message.reply_text(
                    self.translator.t('generating_allocation_chart', user_id=user_id)
                )
            # If called from button, skip the loading message to preserve original report
            
            alloc_img = visualizer.plot_portfolio_allocation(max_sharpe['weights'])
            await context.bot.send_photo(
                chat_id=update.effective_chat.id,
                photo=alloc_img,
                caption=self.translator.t(
                    'allocation_caption',
                    user_id=user_id,
                    portfolio_type=max_sharpe['type']
                )
            )

            # Plot correlation matrix - Send as new message
            if not callback_query:
                await update.message.reply_text(
                    self.translator.t('generating_correlation_chart', user_id=user_id)
                )
            # If called from button, skip the loading message to preserve original report
            
            corr_matrix = optimizer.correlation_matrix()
            corr_img = visualizer.plot_correlation_heatmap(corr_matrix)
            await context.bot.send_photo(
                chat_id=update.effective_chat.id,
                photo=corr_img,
                caption=self.translator.t('correlation_caption', user_id=user_id)
            )

        except Exception as e:
            logger.error(f"Chart generation error: {e}", exc_info=True)
            if callback_query:
                await callback_query.edit_message_text(
                    self.translator.t('chart_warning', user_id=user_id, error=str(e))
                )
            else:
                await update.message.reply_text(
                    self.translator.t('chart_warning', user_id=user_id, error=str(e))
                )


