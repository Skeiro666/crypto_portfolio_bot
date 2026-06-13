"""
Ensemble Strategy Service - Multi-Model Portfolio Optimization

Combines multiple portfolio construction approaches:
1. Mean-Variance Optimization (Markowitz)
2. Risk Parity
3. Equal Weight
4. Market-State Adaptive Allocation

Generates a robust, diversified portfolio recommendation.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class ModelResult:
    """Result from a single model"""
    model_name: str
    weights: Dict[str, float]
    expected_return: float
    volatility: float
    sharpe_ratio: float
    confidence: float  # 0-1, how confident we are in this model


@dataclass
class EnsembleResult:
    """Final ensemble strategy result"""
    final_weights: Dict[str, float]
    expected_return: float
    volatility: float
    sharpe_ratio: float
    model_contributions: Dict[str, float]  # Weight each model contributed
    market_state: str  # 'bull', 'bear', 'neutral'
    strategy_type: str  # 'conservative', 'balanced', 'aggressive'


class EnsembleStrategyService:
    """
    Combines multiple portfolio models to generate robust recommendations
    """

    def __init__(self):
        self.stablecoins = {'USDT', 'USDC', 'DAI', 'BUSD', 'TUSD', 'FRAX', 'LUSD', 'PYUSD'}
        # High-quality coins to recommend for diversification
        self.recommended_coins = [
            # Blue chips
            ('BTC', 'Bitcoin', 'bluechip'),
            ('ETH', 'Ethereum', 'bluechip'),
            ('SOL', 'Solana', 'bluechip'),
            ('AVAX', 'Avalanche', 'bluechip'),
            ('MATIC', 'Polygon', 'bluechip'),
            
            # Mid-cap with growth potential
            ('LINK', 'Chainlink', 'growth'),
            ('UNI', 'Uniswap', 'growth'),
            ('AAVE', 'Aave', 'growth'),
            ('COMP', 'Compound', 'growth'),
            ('SNX', 'Synthetix', 'growth'),
            
            # High potential
            ('STRK', 'StarkNet', 'high_potential'),
            ('ARB', 'Arbitrum', 'high_potential'),
            ('OP', 'Optimism', 'high_potential'),
            ('FET', 'Fetch.ai', 'high_potential'),
            ('RNDR', 'Render', 'high_potential'),
        ]

    def calculate_risk_parity_weights(self, cov_matrix: pd.DataFrame) -> Dict[str, float]:
        """
        Calculate risk parity weights where each asset contributes equal risk
        
        Args:
            cov_matrix: Covariance matrix of returns
            
        Returns:
            Asset weights dict
        """
        n_assets = len(cov_matrix.columns)
        
        # Initial equal weights
        weights = np.ones(n_assets) / n_assets
        
        # Iterative risk parity calculation
        for _ in range(100):
            # Calculate risk contribution
            vol = np.sqrt(np.diag(cov_matrix))
            risk_contribution = weights * vol
            
            # Adjust weights to equalize risk
            weights = weights * (np.mean(risk_contribution) / risk_contribution)
            
            # Normalize
            weights = weights / np.sum(weights)
        
        return dict(zip(cov_matrix.columns, weights))

    def calculate_equal_weight(self, assets: List[str]) -> Dict[str, float]:
        """
        Calculate equal weight portfolio
        
        Args:
            assets: List of asset symbols
            
        Returns:
            Asset weights dict
        """
        weight = 1.0 / len(assets)
        return {asset: weight for asset in assets}

    def calculate_mean_variance_weights(self, optimizer) -> Dict[str, float]:
        """
        Get max Sharpe ratio weights from optimizer
        
        Args:
            optimizer: PortfolioOptimizer instance
            
        Returns:
            Asset weights dict
        """
        result = optimizer.maximize_sharpe_ratio(max_single_weight=0.4, min_stable_weight=0.15)
        return result['weights']

    def assess_market_state(self, returns_df: pd.DataFrame) -> str:
        """
        Assess current market state based on recent returns
        
        Args:
            returns_df: DataFrame of returns
            
        Returns:
            Market state: 'bull', 'bear', or 'neutral'
        """
        # Calculate recent performance (last 30 days)
        recent_returns = returns_df.iloc[-30:]
        
        # Overall market trend
        avg_return = recent_returns.mean().mean()
        volatility = recent_returns.std().mean()
        
        # Classify market state
        if avg_return > 0.002 and volatility < 0.03:
            return 'bull'
        elif avg_return < -0.002 and volatility > 0.04:
            return 'bear'
        else:
            return 'neutral'

    def get_model_confidence(self, model_name: str, market_state: str) -> float:
        """
        Determine model confidence based on market state
        
        Args:
            model_name: Name of the model
            market_state: Current market state
            
        Returns:
            Confidence score (0-1)
        """
        confidence_matrix = {
            'mean_variance': {
                'bull': 0.8,
                'bear': 0.4,  # Less confident in bear markets
                'neutral': 0.6
            },
            'risk_parity': {
                'bull': 0.6,
                'bear': 0.8,  # More robust in bear markets
                'neutral': 0.7
            },
            'equal_weight': {
                'bull': 0.5,
                'bear': 0.6,
                'neutral': 0.6
            }
        }
        
        return confidence_matrix.get(model_name, {}).get(market_state, 0.5)

    def ensemble_weights(self, model_results: List[ModelResult]) -> Dict[str, float]:
        """
        Combine multiple model results using confidence-weighted averaging
        
        Args:
            model_results: List of results from different models
            
        Returns:
            Final ensemble weights
        """
        # Get all unique assets
        all_assets = set()
        for result in model_results:
            all_assets.update(result.weights.keys())
        
        # Calculate total confidence
        total_confidence = sum(result.confidence for result in model_results)
        
        # Weighted average
        final_weights = {}
        for asset in all_assets:
            weighted_sum = 0.0
            for result in model_results:
                weighted_sum += result.weights.get(asset, 0) * result.confidence
            final_weights[asset] = weighted_sum / total_confidence
        
        return final_weights

    def apply_constraints(self, weights: Dict[str, float]) -> Dict[str, float]:
        """
        Apply risk constraints to weights
        
        Args:
            weights: Raw weights
            
        Returns:
            Constrained weights
        """
        # Maximum single asset constraint (40%)
        max_weight = 0.4
        adjusted_weights = {}
        over_limit = {}
        under_limit = {}
        
        for asset, weight in weights.items():
            if weight > max_weight:
                over_limit[asset] = weight - max_weight
                adjusted_weights[asset] = max_weight
            else:
                adjusted_weights[asset] = weight
                under_limit[asset] = max_weight - weight
        
        # Redistribute excess weight to under-allocated assets
        total_excess = sum(over_limit.values())
        if total_excess > 0 and under_limit:
            total_available = sum(under_limit.values())
            for asset in under_limit:
                adjusted_weights[asset] += (under_limit[asset] / total_available) * total_excess
        
        # Minimum stablecoin constraint (15%)
        stable_total = sum(adjusted_weights.get(s, 0) for s in self.stablecoins)
        if stable_total < 0.15:
            # Add more stablecoins
            shortfall = 0.15 - stable_total
            # Distribute among stablecoins present
            stable_coins_present = [s for s in self.stablecoins if s in adjusted_weights]
            if stable_coins_present:
                per_stable = shortfall / len(stable_coins_present)
                for s in stable_coins_present:
                    adjusted_weights[s] += per_stable
                
                # Reduce non-stablecoins proportionally
                non_stable_total = sum(adjusted_weights.get(a, 0) for a in adjusted_weights if a not in self.stablecoins)
                if non_stable_total > 0:
                    scale_factor = (non_stable_total - shortfall) / non_stable_total
                    for asset in adjusted_weights:
                        if asset not in self.stablecoins:
                            adjusted_weights[asset] *= scale_factor
        
        # Normalize
        total = sum(adjusted_weights.values())
        return {k: v / total for k, v in adjusted_weights.items()}

    def generate_ensemble_strategy(
        self,
        returns_df: pd.DataFrame,
        optimizer
    ) -> EnsembleResult:
        """
        Generate ensemble portfolio strategy
        
        Args:
            returns_df: DataFrame of historical returns
            optimizer: PortfolioOptimizer instance
            
        Returns:
            EnsembleResult with final weights and metrics
        """
        # Assess market state
        market_state = self.assess_market_state(returns_df)
        logger.info(f"Market state assessed as: {market_state}")
        
        # Get covariance matrix
        cov_matrix = returns_df.cov() * 365  # Annualized
        
        # Run each model
        model_results = []
        
        # 1. Mean-Variance Optimization (Markowitz)
        mv_weights = self.calculate_mean_variance_weights(optimizer)
        mv_return = optimizer.calculate_portfolio_metrics(np.array(list(mv_weights.values())))[0]
        mv_vol = optimizer.calculate_portfolio_metrics(np.array(list(mv_weights.values())))[1]
        mv_sharpe = optimizer.calculate_portfolio_metrics(np.array(list(mv_weights.values())))[2]
        
        model_results.append(ModelResult(
            model_name='mean_variance',
            weights=mv_weights,
            expected_return=mv_return,
            volatility=mv_vol,
            sharpe_ratio=mv_sharpe,
            confidence=self.get_model_confidence('mean_variance', market_state)
        ))
        
        # 2. Risk Parity
        rp_weights = self.calculate_risk_parity_weights(cov_matrix)
        rp_return = optimizer.calculate_portfolio_metrics(np.array(list(rp_weights.values())))[0]
        rp_vol = optimizer.calculate_portfolio_metrics(np.array(list(rp_weights.values())))[1]
        rp_sharpe = optimizer.calculate_portfolio_metrics(np.array(list(rp_weights.values())))[2]
        
        model_results.append(ModelResult(
            model_name='risk_parity',
            weights=rp_weights,
            expected_return=rp_return,
            volatility=rp_vol,
            sharpe_ratio=rp_sharpe,
            confidence=self.get_model_confidence('risk_parity', market_state)
        ))
        
        # 3. Equal Weight
        eq_weights = self.calculate_equal_weight(returns_df.columns.tolist())
        eq_return = optimizer.calculate_portfolio_metrics(np.array(list(eq_weights.values())))[0]
        eq_vol = optimizer.calculate_portfolio_metrics(np.array(list(eq_weights.values())))[1]
        eq_sharpe = optimizer.calculate_portfolio_metrics(np.array(list(eq_weights.values())))[2]
        
        model_results.append(ModelResult(
            model_name='equal_weight',
            weights=eq_weights,
            expected_return=eq_return,
            volatility=eq_vol,
            sharpe_ratio=eq_sharpe,
            confidence=self.get_model_confidence('equal_weight', market_state)
        ))
        
        # Combine models
        raw_weights = self.ensemble_weights(model_results)
        
        # Apply constraints
        final_weights = self.apply_constraints(raw_weights)
        
        # Calculate final metrics
        final_return, final_vol, final_sharpe = optimizer.calculate_portfolio_metrics(
            np.array(list(final_weights.values()))
        )
        
        # Determine strategy type based on volatility
        if final_vol < 0.15:
            strategy_type = 'conservative'
        elif final_vol < 0.30:
            strategy_type = 'balanced'
        else:
            strategy_type = 'aggressive'
        
        # Calculate model contributions
        total_confidence = sum(r.confidence for r in model_results)
        contributions = {r.model_name: r.confidence / total_confidence for r in model_results}
        
        return EnsembleResult(
            final_weights=final_weights,
            expected_return=final_return,
            volatility=final_vol,
            sharpe_ratio=final_sharpe,
            model_contributions=contributions,
            market_state=market_state,
            strategy_type=strategy_type
        )

    def format_ensemble_result(self, result: EnsembleResult, user_id: int = None, translator=None) -> str:
        """
        Format ensemble result as readable text
        
        Args:
            result: EnsembleResult to format
            user_id: User ID for translation
            translator: Translator instance
            
        Returns:
            Formatted text
        """
        t = translator.t if translator else lambda x, **kwargs: x
        
        # Market state emoji
        state_emoji = {
            'bull': '🟢',
            'bear': '🔴',
            'neutral': '🟡'
        }
        
        state_labels = {
            'bull': t('market_bull', user_id=user_id),
            'bear': t('market_bear', user_id=user_id),
            'neutral': t('market_neutral', user_id=user_id)
        }
        
        strategy_emoji = {
            'conservative': '🛡️',
            'balanced': '⚖️',
            'aggressive': '🚀'
        }
        
        strategy_labels = {
            'conservative': t('strategy_conservative', user_id=user_id),
            'balanced': t('strategy_balanced', user_id=user_id),
            'aggressive': t('strategy_aggressive', user_id=user_id)
        }
        
        text = f"🎯 {t('ensemble_strategy', user_id=user_id)}\n\n"
        
        # Market state
        text += f"{state_emoji[result.market_state]} **{state_labels[result.market_state]}**\n\n"
        
        # Strategy type
        text += f"{strategy_emoji[result.strategy_type]} **{strategy_labels[result.strategy_type]}**\n\n"
        
        # Model contributions
        text += t('model_contributions', user_id=user_id) + "\n"
        for model, weight in result.model_contributions.items():
            model_names = {
                'mean_variance': t('model_mean_variance', user_id=user_id),
                'risk_parity': t('model_risk_parity', user_id=user_id),
                'equal_weight': t('model_equal_weight', user_id=user_id)
            }
            text += f"  • {model_names.get(model, model)}: {weight:.0%}\n"
        
        text += "\n"
        
        # Final allocation
        text += t('final_allocation', user_id=user_id) + "\n"
        sorted_weights = sorted(result.final_weights.items(), key=lambda x: x[1], reverse=True)
        for asset, weight in sorted_weights:
            if weight > 0.005:  # Only show significant positions
                text += f"  • {asset}: {weight:.1%}\n"
        
        text += "\n"
        
        # Metrics
        text += f"{t('metric_return', user_id=user_id)}: {result.expected_return:+.1%}\n"
        text += f"{t('metric_volatility', user_id=user_id)}: {result.volatility:.1%}\n"
        text += f"{t('metric_sharpe_ratio', user_id=user_id)}: {result.sharpe_ratio:.2f}\n\n"
        
        # Notes based on market state
        if result.market_state == 'bear':
            text += t('note_bear_market', user_id=user_id) + "\n"
        elif result.market_state == 'bull':
            text += t('note_bull_market', user_id=user_id) + "\n"
        else:
            text += t('note_neutral_market', user_id=user_id) + "\n"
        
        return text
    
    def suggest_expansion_coins(self, current_holdings: Dict[str, float], returns_df: pd.DataFrame, 
                              max_recommendations: int = 3) -> List[Dict]:
        """
        Suggest additional coins to add to the portfolio for better diversification.
        
        Args:
            current_holdings: Current portfolio holdings (symbol -> USD value)
            returns_df: DataFrame of historical returns
            max_recommendations: Maximum number of coins to recommend
            
        Returns:
            List of recommendations with symbol, name, type, correlation, and recommendation weight
        """
        recommendations = []
        current_symbols = set(current_holdings.keys())
        
        for symbol, name, coin_type in self.recommended_coins:
            # Skip coins already in portfolio
            if symbol in current_symbols:
                continue
                
            # Calculate correlation if we have data
            if symbol in returns_df.columns:
                # Calculate average correlation with current holdings
                correlations = []
                for holding in current_symbols:
                    if holding in returns_df.columns:
                        corr = returns_df[symbol].corr(returns_df[holding])
                        correlations.append(corr)
                
                avg_correlation = sum(correlations) / len(correlations) if correlations else 0.5
            else:
                # Default correlation if no data
                avg_correlation = 0.5
            
            # Score: lower correlation = better diversification
            # Also consider coin type (bluechips more stable)
            diversification_score = (1 - avg_correlation) * 100
            
            # Blue chips get bonus points for stability
            if coin_type == 'bluechip':
                diversification_score += 10
            elif coin_type == 'growth':
                diversification_score += 5
            
            recommendations.append({
                'symbol': symbol,
                'name': name,
                'type': coin_type,
                'correlation': avg_correlation,
                'score': diversification_score,
                'suggested_weight': min(0.15, max(0.05, (1 - avg_correlation) * 0.15))
            })
        
        # Sort by diversification score descending
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return recommendations[:max_recommendations]
    
    def format_expansion_recommendations(self, recommendations: List[Dict], user_id: int = None, 
                                       translator=None) -> str:
        """
        Format expansion recommendations as readable text
        
        Args:
            recommendations: List of recommendations from suggest_expansion_coins
            user_id: User ID for translation
            translator: Translator instance
            
        Returns:
            Formatted text
        """
        t = translator.t if translator else lambda x, **kwargs: x
        
        if not recommendations:
            return ""
        
        type_labels = {
            'bluechip': t('coin_type_bluechip', user_id=user_id),
            'growth': t('coin_type_growth', user_id=user_id),
            'high_potential': t('coin_type_high_potential', user_id=user_id)
        }
        
        type_emojis = {
            'bluechip': '💎',
            'growth': '📈',
            'high_potential': '🚀'
        }
        
        text = f"\n✨ {t('expansion_recommendations', user_id=user_id)}\n\n"
        
        for rec in recommendations:
            text += f"{type_emojis[rec['type']]} **{rec['symbol']}** ({rec['name']})\n"
            text += f"   • {t('recommendation_type', user_id=user_id)}: {type_labels[rec['type']]}\n"
            text += f"   • {t('correlation', user_id=user_id)}: {rec['correlation']:.2f}\n"
            text += f"   • {t('suggested_allocation', user_id=user_id)}: {rec['suggested_weight']:.1%}\n\n"
        
        text += t('expansion_note', user_id=user_id) + "\n"
        
        return text
