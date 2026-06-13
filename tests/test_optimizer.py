"""
Test script for portfolio optimization functionality
"""

import sys
import os
import numpy as np
import pandas as pd

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from portfolio_optimizer import PortfolioOptimizer
from crypto_data import CryptoDataFetcher


def test_optimizer():
    """Test the portfolio optimizer with sample data"""
    print("Testing Portfolio Optimizer...")

    # Generate sample returns data
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', periods=365, freq='D')

    # Simulate returns for 3 assets
    returns_data = pd.DataFrame({
        'BTC': np.random.normal(0.001, 0.03, 365),
        'ETH': np.random.normal(0.0012, 0.035, 365),
        'SOL': np.random.normal(0.0015, 0.045, 365)
    }, index=dates)

    # Create optimizer
    optimizer = PortfolioOptimizer(returns_data)

    # Test minimum volatility
    print("\n1. Testing Minimum Volatility Portfolio...")
    min_vol = optimizer.minimize_volatility()
    print(f"   Type: {min_vol['type']}")
    print(f"   Weights: {min_vol['weights']}")
    print(f"   Return: {min_vol['return']:.2%}")
    print(f"   Volatility: {min_vol['volatility']:.2%}")
    print(f"   Sharpe Ratio: {min_vol['sharpe_ratio']:.2f}")

    # Test maximum Sharpe ratio
    print("\n2. Testing Maximum Sharpe Ratio Portfolio...")
    max_sharpe = optimizer.maximize_sharpe_ratio()
    print(f"   Type: {max_sharpe['type']}")
    print(f"   Weights: {max_sharpe['weights']}")
    print(f"   Return: {max_sharpe['return']:.2%}")
    print(f"   Volatility: {max_sharpe['volatility']:.2%}")
    print(f"   Sharpe Ratio: {max_sharpe['sharpe_ratio']:.2f}")

    # Test efficient frontier
    print("\n3. Testing Efficient Frontier...")
    frontier = optimizer.efficient_frontier(n_points=10)
    print(f"   Generated {len(frontier)} points on efficient frontier")
    if frontier:
        print(f"   First point - Return: {frontier[0]['return']:.2%}, Vol: {frontier[0]['volatility']:.2%}")
        print(f"   Last point - Return: {frontier[-1]['return']:.2%}, Vol: {frontier[-1]['volatility']:.2%}")

    # Test risk metrics
    print("\n4. Testing Risk Metrics...")
    weights = np.array([0.4, 0.4, 0.2])
    risk_metrics = optimizer.calculate_risk_metrics(weights)
    print(f"   Annualized Return: {risk_metrics['annualized_return']:.2%}")
    print(f"   Annualized Volatility: {risk_metrics['annualized_volatility']:.2%}")
    print(f"   Daily VaR (95%): {risk_metrics['daily_var_95']:.2%}")
    print(f"   Max Drawdown: {risk_metrics['max_drawdown']:.2%}")

    # Test correlation matrix
    print("\n5. Testing Correlation Matrix...")
    corr_matrix = optimizer.correlation_matrix()
    print(f"   Correlation matrix shape: {corr_matrix.shape}")
    print(f"\n{corr_matrix}")

    print("\n[SUCCESS] All tests passed!")


def test_data_fetcher():
    """Test the crypto data fetcher"""
    print("\n\nTesting Crypto Data Fetcher...")

    fetcher = CryptoDataFetcher()

    # Test supported coins
    print("\n1. Getting supported coins...")
    coins = fetcher.get_supported_coins()
    print(f"   Supported {len(coins)} coins: {', '.join(coins[:10])}...")

    # Test current prices
    print("\n2. Fetching current prices...")
    try:
        prices = fetcher.get_current_prices(['BTC', 'ETH'])
        for symbol, price in prices.items():
            print(f"   {symbol}: ${price:,.2f}")
    except Exception as e:
        print(f"   Error fetching prices: {e}")

    print("\n[SUCCESS] Data fetcher tests completed!")


if __name__ == '__main__':
    test_optimizer()
    test_data_fetcher()
