"""
Portfolio Strategy Service - Layer 2

Generates three risk-profile strategies instead of a single max-Sharpe output:
- Conservative (保守): Higher stablecoin allocation, lower volatility
- Balanced (平衡): Moderate risk, diversified
- Aggressive (激进): Higher crypto exposure, higher expected return

Uses risk-parity weighting with trend filtering.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class StrategyProfile:
    """A single strategy profile"""
    name: str           # 'conservative', 'balanced', 'aggressive'
    label: str          # Display label
    weights: Dict[str, float]
    expected_return: float
    expected_volatility: float
    sharpe_ratio: float
    description: str
    risk_level: str     # Low / Medium / High
    emoji: str


@dataclass
class RebalanceResult:
    """Complete rebalancing result with 3 strategies"""
    strategies: List[StrategyProfile]
    current_holdings: Dict[str, float]
    market_state: Optional[str] = None  # 'bull', 'neutral', 'bear'
    recommendation: str = ""  # Which strategy is recommended


class PortfolioStrategyService:
    """
    Generates Conservative / Balanced / Aggressive portfolio strategies
    with risk-parity weighting and optional market-state filtering.
    """

    # Stablecoin symbols
    STABLECOINS = {'USDT', 'USDC', 'DAI', 'BUSD', 'TUSD', 'FRAX', 'LUSD', 'PYUSD'}

    # Risk profile configurations
    PROFILES = {
        'conservative': {
            'label': '保守',
            'emoji': '🛡️',
            'risk_level': 'Low',
            'stablecoin_floor': 0.25,   # Minimum 25% stablecoins
            'stablecoin_cap': 0.50,     # Maximum 50% stablecoins
            'max_single_asset': 0.40,   # Max 40% in one non-stable asset
            'vol_scalar': 0.5,          # Scale down crypto weights by volatility
            'description': '高稳定币占比，低波动率，适合震荡/熊市',
        },
        'balanced': {
            'label': '平衡',
            'emoji': '⚖️',
            'risk_level': 'Medium',
            'stablecoin_floor': 0.10,
            'stablecoin_cap': 0.30,
            'max_single_asset': 0.50,
            'vol_scalar': 1.0,
            'description': '均衡配置，兼顾收益和风险控制',
        },
        'aggressive': {
            'label': '激进',
            'emoji': '🚀',
            'risk_level': 'High',
            'stablecoin_floor': 0.0,
            'stablecoin_cap': 0.15,
            'max_single_asset': 0.65,
            'vol_scalar': 1.5,
            'description': '最大化加密资产敞口，适合牛市行情',
        },
    }

    def __init__(self, risk_free_rate: float = 0.02):
        self.risk_free_rate = risk_free_rate

    def generate_strategies(
        self,
        holdings: Dict[str, float],
        prices_df: pd.DataFrame,
        returns_df: pd.DataFrame,
        market_state: Optional[str] = None
    ) -> RebalanceResult:
        """
        Generate three strategies based on current holdings and market data.

        Args:
            holdings: {symbol: USD_value} current holdings
            prices_df: Historical price DataFrame
            returns_df: Daily returns DataFrame
            market_state: Optional 'bull', 'neutral', 'bear'

        Returns:
            RebalanceResult with 3 strategy profiles
        """
        symbols = list(holdings.keys())
        total_value = sum(holdings.values())

        # Identify stablecoins vs crypto assets
        stablecoin_symbols = [s for s in symbols if s.upper() in self.STABLECOINS]
        crypto_symbols = [s for s in symbols if s.upper() not in self.STABLECOINS]

        # Calculate inverse-volatility weights for crypto assets (risk-parity)
        ivp_weights = self._inverse_volatility_weights(returns_df, crypto_symbols)

        # Calculate momentum scores for trend filtering
        momentum_scores = self._calculate_momentum(prices_df, crypto_symbols)

        # Blend: 60% risk-parity + 40% momentum tilt
        blended_weights = self._blend_weights(ivp_weights, momentum_scores, alpha=0.6)

        # Generate each strategy
        strategies = []
        for profile_key, profile_cfg in self.PROFILES.items():
            weights = self._apply_profile(
                blended_weights, stablecoin_symbols, crypto_symbols,
                profile_cfg, total_value, market_state
            )

            # Calculate expected metrics
            exp_ret, exp_vol, sharpe = self._estimate_metrics(
                weights, returns_df, stablecoin_symbols
            )

            strategy = StrategyProfile(
                name=profile_key,
                label=profile_cfg['label'],
                emoji=profile_cfg['emoji'],
                weights=weights,
                expected_return=exp_ret,
                expected_volatility=exp_vol,
                sharpe_ratio=sharpe,
                description=profile_cfg['description'],
                risk_level=profile_cfg['risk_level'],
            )
            strategies.append(strategy)

        # Determine recommendation based on market state
        recommendation = self._recommend_strategy(market_state)

        return RebalanceResult(
            strategies=strategies,
            current_holdings=holdings,
            market_state=market_state,
            recommendation=recommendation,
        )

    def _inverse_volatility_weights(
        self,
        returns_df: pd.DataFrame,
        crypto_symbols: List[str]
    ) -> Dict[str, float]:
        """
        Calculate inverse-volatility weights (risk parity approximation).
        Lower volatility assets get higher weight.
        """
        weights = {}
        total_inv_vol = 0.0

        for symbol in crypto_symbols:
            if symbol in returns_df.columns:
                vol = returns_df[symbol].std() * np.sqrt(365)
                if vol > 0:
                    inv_vol = 1.0 / vol
                    weights[symbol] = inv_vol
                    total_inv_vol += inv_vol
                else:
                    weights[symbol] = 1.0
                    total_inv_vol += 1.0
            else:
                weights[symbol] = 1.0
                total_inv_vol += 1.0

        # Normalize
        if total_inv_vol > 0:
            for s in weights:
                weights[s] /= total_inv_vol

        return weights

    def _calculate_momentum(
        self,
        prices_df: pd.DataFrame,
        crypto_symbols: List[str]
    ) -> Dict[str, float]:
        """
        Calculate momentum scores: 30-day return normalized to [0, 1].
        Higher momentum = more weight.
        """
        scores = {}
        raw_scores = []

        for symbol in crypto_symbols:
            if symbol in prices_df.columns and len(prices_df[symbol]) >= 30:
                recent = prices_df[symbol].iloc[-1]
                past = prices_df[symbol].iloc[-30]
                if past > 0:
                    ret_30d = (recent - past) / past
                    scores[symbol] = ret_30d
                    raw_scores.append(ret_30d)
                    continue
            scores[symbol] = 0.0

        # Normalize to [0.1, 1.0] range (minimum floor to avoid zero weight)
        if raw_scores:
            min_s = min(raw_scores)
            max_s = max(raw_scores)
            spread = max_s - min_s if max_s > min_s else 1.0
            for symbol in crypto_symbols:
                raw = scores[symbol]
                normalized = (raw - min_s) / spread
                scores[symbol] = 0.1 + normalized * 0.9  # Map to [0.1, 1.0]
        else:
            for symbol in crypto_symbols:
                scores[symbol] = 0.5

        return scores

    def _blend_weights(
        self,
        ivp_weights: Dict[str, float],
        momentum_scores: Dict[str, float],
        alpha: float = 0.6
    ) -> Dict[str, float]:
        """
        Blend risk-parity weights with momentum tilt.
        alpha=0.6 means 60% risk-parity, 40% momentum.
        """
        blended = {}
        all_symbols = set(ivp_weights.keys()) | set(momentum_scores.keys())

        for symbol in all_symbols:
            w_ivp = ivp_weights.get(symbol, 0.0)
            w_mom = momentum_scores.get(symbol, 0.5)

            # Normalize momentum score to look like a weight distribution
            # by multiplying IVP weight with momentum factor
            blended[symbol] = w_ivp * (alpha + (1 - alpha) * w_mom)

        # Re-normalize to sum to 1
        total = sum(blended.values())
        if total > 0:
            for s in blended:
                blended[s] /= total

        return blended

    def _apply_profile(
        self,
        blended_weights: Dict[str, float],
        stablecoin_symbols: List[str],
        crypto_symbols: List[str],
        profile_cfg: dict,
        total_value: float,
        market_state: Optional[str]
    ) -> Dict[str, float]:
        """
        Apply risk profile constraints to blended weights.
        Adjusts stablecoin allocation based on profile and market state.
        """
        stablecoin_floor = profile_cfg['stablecoin_floor']
        stablecoin_cap = profile_cfg['stablecoin_cap']
        max_single = profile_cfg['max_single_asset']
        vol_scalar = profile_cfg['vol_scalar']

        # Market state adjustment
        if market_state == 'bull':
            # Bull: reduce stablecoins, increase crypto
            stablecoin_floor = max(0, stablecoin_floor - 0.10)
            stablecoin_cap = max(0.05, stablecoin_cap - 0.10)
        elif market_state == 'bear':
            # Bear: increase stablecoins, reduce crypto
            stablecoin_floor = min(0.50, stablecoin_floor + 0.15)
            stablecoin_cap = min(0.70, stablecoin_cap + 0.20)

        # Determine stablecoin allocation
        # If user already has stablecoins, use that as baseline
        current_stable_pct = sum(
            total_value and v / total_value or 0
            for k, v in [(s, blended_weights.get(s, 0) * total_value) for s in stablecoin_symbols]
        )

        # Target stablecoin allocation
        if current_stable_pct > 0:
            # User has stablecoins - use a proportion between current and floor
            stablecoin_target = max(stablecoin_floor, min(stablecoin_cap, current_stable_pct))
        else:
            stablecoin_target = stablecoin_floor

        # For conservative profile, always ensure minimum stablecoin
        stablecoin_target = max(stablecoin_floor, min(stablecoin_cap, stablecoin_target))

        # Crypto allocation = remainder
        crypto_total = 1.0 - stablecoin_target

        # Apply vol_scalar to crypto weights and cap at max_single
        raw_crypto_weights = {s: blended_weights.get(s, 0) for s in crypto_symbols}
        raw_total = sum(raw_crypto_weights.values())

        if raw_total > 0:
            # Scale by vol_scalar then normalize
            scaled = {s: w * vol_scalar for s, w in raw_crypto_weights.items()}
            scaled_total = sum(scaled.values())

            crypto_weights = {}
            for s, w in scaled.items():
                weight = (w / scaled_total) * crypto_total if scaled_total > 0 else 0
                # Cap at max_single
                crypto_weights[s] = min(max_single, weight)

            # Redistribute excess from capping
            excess = crypto_total - sum(crypto_weights.values())
            if excess > 0.01 and len(crypto_weights) > 1:
                # Give excess to uncapped assets proportionally
                uncapped = {s: w for s, w in crypto_weights.items() if w < max_single - 0.01}
                if uncapped:
                    uncapped_total = sum(uncapped.values())
                    for s in uncapped:
                        extra = excess * (uncapped[s] / uncapped_total) if uncapped_total > 0 else 0
                        crypto_weights[s] = min(max_single, crypto_weights[s] + extra)
        else:
            # Equal weight if no data
            equal_w = crypto_total / len(crypto_symbols) if crypto_symbols else 0
            crypto_weights = {s: equal_w for s in crypto_symbols}

        # Build final weights
        final_weights = {}

        # Stablecoins: distribute evenly among available stablecoins
        if stablecoin_symbols:
            per_stable = stablecoin_target / len(stablecoin_symbols)
            for s in stablecoin_symbols:
                final_weights[s] = per_stable
        else:
            # No stablecoins in portfolio - add recommended USDT
            if stablecoin_target > 0.01:
                final_weights['USDT'] = stablecoin_target
                # Reduce crypto proportionally
                scale = (1.0 - stablecoin_target)
                for s in crypto_weights:
                    crypto_weights[s] *= scale

        # Add crypto weights
        for s, w in crypto_weights.items():
            if w > 0.005:  # Skip dust allocations
                final_weights[s] = w

        # Final normalization to ensure sum = 1.0
        total = sum(final_weights.values())
        if total > 0:
            for s in final_weights:
                final_weights[s] /= total

        # Round
        for s in final_weights:
            final_weights[s] = round(final_weights[s], 4)

        return final_weights

    def _estimate_metrics(
        self,
        weights: Dict[str, float],
        returns_df: pd.DataFrame,
        stablecoin_symbols: List[str]
    ) -> Tuple[float, float, float]:
        """Estimate expected return, volatility, and Sharpe ratio"""
        symbols_in_returns = [s for s in weights if s in returns_df.columns]

        if not symbols_in_returns:
            return 0.0, 0.0, 0.0

        w_array = np.array([weights.get(s, 0) for s in symbols_in_returns])
        w_sum = w_array.sum()
        if w_sum > 0:
            w_array /= w_sum

        # Annualized metrics from historical data
        mean_returns = returns_df[symbols_in_returns].mean() * 365
        cov_matrix = returns_df[symbols_in_returns].cov() * 365

        portfolio_return = np.dot(w_array, mean_returns.values)
        portfolio_vol = np.sqrt(np.dot(w_array, np.dot(cov_matrix.values, w_array)))

        # Stablecoins contribute 0 return and 0 volatility (approximately)
        stable_weight = sum(weights.get(s, 0) for s in stablecoin_symbols if s not in symbols_in_returns)
        portfolio_return = portfolio_return * (1 - stable_weight) + 0.04 * stable_weight  # ~4% stable yield
        portfolio_vol = portfolio_vol * (1 - stable_weight)

        sharpe = (portfolio_return - self.risk_free_rate) / portfolio_vol if portfolio_vol > 0 else 0

        return portfolio_return, portfolio_vol, sharpe

    def _recommend_strategy(self, market_state: Optional[str]) -> str:
        """Recommend a strategy based on market state"""
        if market_state == 'bull':
            return 'aggressive'
        elif market_state == 'bear':
            return 'conservative'
        else:
            return 'balanced'

    def format_rebalance_report(
        self,
        result: RebalanceResult,
        user_id: int = None,
        translator=None
    ) -> str:
        """
        Format rebalancing report as Telegram message.

        Shows 3 strategies side by side with current holdings comparison.
        """
        total_value = sum(result.current_holdings.values())

        report = "🎯 **动态再平衡建议**\n\n"

        if result.market_state:
            state_labels = {
                'bull': '🟢 牛市 (Risk On)',
                'bear': '🔴 熊市 (Risk Off)',
                'neutral': '🟡 震荡 (Neutral)',
            }
            state_text = state_labels.get(result.market_state, result.market_state)
            report += f"**市场状态**: {state_text}\n\n"

        for strategy in result.strategies:
            is_recommended = (strategy.name == result.recommendation)
            star = " ⭐ 推荐" if is_recommended else ""

            report += f"{strategy.emoji} **{strategy.label}策略**{star}\n"
            report += f"_{strategy.description}_\n"
            report += f"风险等级: {strategy.risk_level}\n\n"

            # Show weights sorted by value descending
            sorted_weights = sorted(
                strategy.weights.items(), key=lambda x: x[1], reverse=True
            )
            for symbol, weight in sorted_weights:
                if weight > 0.005:
                    report += f"  • {symbol}: {weight:.0%}\n"

            report += f"\n  预期年化: {strategy.expected_return:+.1%}"
            report += f" | 波动率: {strategy.expected_volatility:.1%}"
            report += f" | 夏普: {strategy.sharpe_ratio:.2f}\n\n"

            # Show rebalancing orders for this strategy
            orders = self._calculate_orders(
                result.current_holdings, strategy.weights, total_value
            )
            if orders:
                report += "  **调仓操作**:\n"
                for order in orders:
                    report += f"  {order}\n"
                report += "\n"

            report += "───────────────────\n\n"

        report += "⚠️ _以上建议基于历史数据和当前市场状态，请结合个人判断决策_"

        return report

    def _calculate_orders(
        self,
        current_holdings: Dict[str, float],
        target_weights: Dict[str, float],
        total_value: float
    ) -> List[str]:
        """Calculate specific buy/sell orders to reach target weights"""
        orders = []
        all_symbols = set(current_holdings.keys()) | set(target_weights.keys())

        for symbol in sorted(all_symbols):
            current_value = current_holdings.get(symbol, 0)
            target_value = total_value * target_weights.get(symbol, 0)
            diff = target_value - current_value

            if abs(diff) < 5:  # Skip small differences
                continue

            if diff > 0:
                orders.append(f"🛍️ 买入 {symbol}: ${diff:,.0f}")
            else:
                orders.append(f"🛒 卖出 {symbol}: ${abs(diff):,.0f}")

        return orders
