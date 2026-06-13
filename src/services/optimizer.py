"""
Portfolio Optimization Service
Implements Modern Portfolio Theory (MPT) with Mean-Variance Optimization
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm
from typing import Dict, List, Tuple, Optional

from config.constants import PortfolioConstants


class PortfolioOptimizer:
    """
    Cryptocurrency portfolio optimizer using Markowitz Mean-Variance model
    """

    def __init__(self, returns_data: pd.DataFrame):
        """
        Initialize optimizer with historical returns data

        Args:
            returns_data: DataFrame with columns as crypto symbols and rows as daily returns
        """
        self.returns = returns_data
        self.n_assets = returns_data.shape[1]
        self.assets = returns_data.columns.tolist()

    def calculate_portfolio_metrics(
        self,
        weights: np.ndarray
    ) -> Tuple[float, float, float]:
        """
        Calculate portfolio return, volatility, and Sharpe ratio

        Args:
            weights: Asset allocation weights

        Returns:
            Tuple of (portfolio_return, portfolio_volatility, sharpe_ratio)
        """
        # Annualized metrics
        mean_returns = self.returns.mean() * PortfolioConstants.ANNUALIZATION_FACTOR
        cov_matrix = self.returns.cov() * PortfolioConstants.ANNUALIZATION_FACTOR

        portfolio_return = np.sum(mean_returns * weights)
        portfolio_volatility = np.sqrt(
            np.dot(weights.T, np.dot(cov_matrix, weights))
        )

        # Calculate Sharpe ratio
        sharpe_ratio = (
            (portfolio_return - PortfolioConstants.RISK_FREE_RATE) /
            portfolio_volatility
        )

        return portfolio_return, portfolio_volatility, sharpe_ratio

    def _create_optimization_bounds(self) -> Tuple:
        """Create bounds for optimization (min_weight, max_weight) for each asset"""
        return tuple(
            (PortfolioConstants.MIN_WEIGHT, PortfolioConstants.MAX_WEIGHT)
            for _ in range(self.n_assets)
        )

    def _create_weight_sum_constraint(self) -> Dict:
        """Create constraint that weights must sum to 1"""
        return {'type': 'eq', 'fun': lambda x: np.sum(x) - PortfolioConstants.WEIGHT_SUM}

    def _optimize(
        self,
        objective_func,
        initial_weights: np.ndarray = None,
        extra_constraints: List[Dict] = None
    ) -> Dict:
        """
        Generic optimization method

        Args:
            objective_func: Function to minimize
            initial_weights: Starting weights (default: equal weight)
            extra_constraints: Additional constraints

        Returns:
            Optimization result dictionary
        """
        if initial_weights is None:
            initial_weights = np.ones(self.n_assets) / self.n_assets

        bounds = self._create_optimization_bounds()
        constraints = [self._create_weight_sum_constraint()]

        if extra_constraints:
            constraints.extend(extra_constraints)

        result = minimize(
            fun=objective_func,
            x0=initial_weights,
            method=PortfolioConstants.OPTIMIZATION_METHOD,
            bounds=bounds,
            constraints=constraints,
            options={'maxiter': PortfolioConstants.MAX_ITERATIONS}
        )

        return result

    def minimize_volatility(self) -> Dict:
        """
        Find the minimum volatility portfolio

        Returns:
            Dictionary with optimal weights and metrics
        """
        result = self._optimize(
            objective_func=lambda w: self.calculate_portfolio_metrics(w)[1]
        )

        if result.success:
            opt_weights = result.x
            ret, vol, sharpe = self.calculate_portfolio_metrics(opt_weights)

            return {
                'weights': dict(
                    zip(self.assets, opt_weights.round(4))
                ),
                'return': ret,
                'volatility': vol,
                'sharpe_ratio': sharpe,
                'type': 'Minimum Volatility'
            }
        else:
            raise Exception("Optimization failed")

    def maximize_sharpe_ratio(self, max_single_weight: float = 0.5, min_stable_weight: float = 0.2) -> Dict:
        """
        Find the maximum Sharpe ratio portfolio with risk constraints

        Args:
            max_single_weight: Maximum weight for any single asset (default: 50%)
            min_stable_weight: Minimum combined weight for stablecoins (default: 20%)

        Returns:
            Dictionary with optimal weights and metrics
        """
        # Define stablecoins
        stablecoins = {'USDT', 'USDC', 'DAI', 'BUSD', 'TUSD', 'FRAX', 'LUSD', 'PYUSD'}
        
        # Create constraints
        extra_constraints = []
        
        # Maximum single asset constraint
        for i in range(self.n_assets):
            extra_constraints.append({
                'type': 'ineq',
                'fun': lambda w, idx=i: max_single_weight - w[idx]
            })
        
        # Minimum stablecoin constraint if any stablecoins are in the portfolio
        stable_indices = [i for i, asset in enumerate(self.assets) if asset in stablecoins]
        if stable_indices:
            extra_constraints.append({
                'type': 'ineq',
                'fun': lambda w: sum(w[i] for i in stable_indices) - min_stable_weight
            })

        result = self._optimize(
            objective_func=lambda w: -self.calculate_portfolio_metrics(w)[2],
            extra_constraints=extra_constraints
        )

        if result.success:
            opt_weights = result.x
            ret, vol, sharpe = self.calculate_portfolio_metrics(opt_weights)

            return {
                'weights': dict(
                    zip(self.assets, opt_weights.round(4))
                ),
                'return': ret,
                'volatility': vol,
                'sharpe_ratio': sharpe,
                'type': 'Maximum Sharpe Ratio'
            }
        else:
            raise Exception("Optimization failed")

    def efficient_frontier(
        self,
        n_points: int = PortfolioConstants.DEFAULT_FRONTIER_POINTS
    ) -> List[Dict]:
        """
        Calculate the efficient frontier

        Args:
            n_points: Number of points on the frontier

        Returns:
            List of dictionaries with portfolio metrics along the efficient frontier
        """
        # Find min and max possible returns
        min_ret_portfolio = self.minimize_volatility()
        max_ret_portfolio = self.maximize_sharpe_ratio()

        target_returns = np.linspace(
            min_ret_portfolio['return'],
            max_ret_portfolio['return'] * 1.2,
            n_points
        )

        frontier = []
        base_constraint = self._create_weight_sum_constraint()

        for target_ret in target_returns:
            # Create return target constraint
            return_constraint = {
                'type': 'eq',
                'fun': lambda x, tr=target_ret: (
                    self.calculate_portfolio_metrics(x)[0] - tr
                )
            }

            result = self._optimize(
                objective_func=lambda w: self.calculate_portfolio_metrics(w)[1],
                extra_constraints=[return_constraint]
            )

            if result.success:
                opt_weights = result.x
                ret, vol, sharpe = self.calculate_portfolio_metrics(opt_weights)

                frontier.append({
                    'return': ret,
                    'volatility': vol,
                    'sharpe_ratio': sharpe,
                    'weights': dict(
                        zip(self.assets, opt_weights.round(4))
                    )
                })

        return frontier

    def calculate_risk_metrics(
        self,
        weights: np.ndarray,
        confidence_level: float = PortfolioConstants.DEFAULT_CONFIDENCE_LEVEL
    ) -> Dict:
        """
        Calculate detailed risk metrics

        Args:
            weights: Asset allocation weights
            confidence_level: Confidence level for VaR calculation

        Returns:
            Dictionary with risk metrics
        """
        portfolio_returns = np.dot(self.returns.values, weights)

        mean_return = np.mean(portfolio_returns) * PortfolioConstants.ANNUALIZATION_FACTOR
        volatility = np.std(portfolio_returns) * np.sqrt(
            PortfolioConstants.ANNUALIZATION_FACTOR
        )

        # Value at Risk (parametric)
        z_score = norm.ppf(1 - confidence_level)
        var_daily = -(
            mean_return / PortfolioConstants.ANNUALIZATION_FACTOR +
            z_score * volatility / np.sqrt(PortfolioConstants.ANNUALIZATION_FACTOR)
        )

        # Conditional Value at Risk (Expected Shortfall)
        percentile_threshold = (1 - confidence_level) * 100
        threshold_value = np.percentile(portfolio_returns, percentile_threshold)
        cvar_daily = -np.mean(portfolio_returns[portfolio_returns < threshold_value])

        # Maximum Drawdown
        cumulative_returns = (1 + pd.Series(portfolio_returns)).cumprod()
        rolling_max = cumulative_returns.expanding().max()
        drawdowns = cumulative_returns / rolling_max - 1
        max_drawdown = drawdowns.min()

        return {
            'annualized_return': mean_return,
            'annualized_volatility': volatility,
            'daily_var_95': var_daily,
            'daily_cvar_95': cvar_daily,
            'max_drawdown': max_drawdown,
            'skewness': pd.Series(portfolio_returns).skew(),
            'kurtosis': pd.Series(portfolio_returns).kurtosis()
        }

    def correlation_matrix(self) -> pd.DataFrame:
        """
        Calculate correlation matrix between assets

        Returns:
            Correlation matrix DataFrame
        """
        return self.returns.corr()
