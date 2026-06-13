"""
Visualization Service
Generates charts for portfolio optimization results
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
from typing import Dict, List, Optional
import io
import base64

from config.constants import VisualizationConstants


class PortfolioVisualizer:
    """
    Creates visualizations for portfolio optimization results
    """

    @staticmethod
    def _create_buffer_image(save_path: Optional[str] = None) -> io.BytesIO:
        """
        Convert current matplotlib figure to BytesIO buffer

        Args:
            save_path: Optional path to save the figure first

        Returns:
            BytesIO buffer containing the image
        """
        if save_path:
            plt.savefig(
                save_path,
                dpi=VisualizationConstants.DEFAULT_DPI,
                bbox_inches='tight'
            )

        buf = io.BytesIO()
        plt.savefig(
            buf,
            format=VisualizationConstants.FIGURE_FORMAT,
            dpi=VisualizationConstants.DEFAULT_DPI,
            bbox_inches='tight'
        )
        buf.seek(0)
        plt.close()

        return buf

    @staticmethod
    def plot_efficient_frontier(
        frontier: List[Dict],
        min_vol_portfolio: Dict,
        max_sharpe_portfolio: Dict,
        save_path: Optional[str] = None
    ) -> io.BytesIO:
        """
        Plot the efficient frontier with optimal portfolios marked

        Args:
            frontier: List of portfolios on the efficient frontier
            min_vol_portfolio: Minimum volatility portfolio
            max_sharpe_portfolio: Maximum Sharpe ratio portfolio
            save_path: Optional path to save the figure

        Returns:
            BytesIO buffer containing the image
        """
        volatilities = [p['volatility'] for p in frontier]
        returns = [p['return'] for p in frontier]
        sharpe_ratios = [p['sharpe_ratio'] for p in frontier]

        plt.figure(figsize=VisualizationConstants.FRONTIER_FIGSIZE)

        # Plot efficient frontier
        plt.scatter(
            volatilities, returns,
            c=sharpe_ratios,
            cmap=VisualizationConstants.FRONTIER_COLORMAP,
            marker='o',
            s=VisualizationConstants.FRONTIER_MARKER_SIZE,
            alpha=VisualizationConstants.FRONTIER_ALPHA,
            label='Efficient Frontier'
        )

        # Plot minimum volatility portfolio
        plt.scatter(
            min_vol_portfolio['volatility'],
            min_vol_portfolio['return'],
            marker='*',
            s=300,
            color='red',
            label=f"Min Volatility (Sharpe: {min_vol_portfolio['sharpe_ratio']:.2f})"
        )

        # Plot maximum Sharpe ratio portfolio
        plt.scatter(
            max_sharpe_portfolio['volatility'],
            max_sharpe_portfolio['return'],
            marker='*',
            s=300,
            color='gold',
            label=f"Max Sharpe Ratio (Sharpe: {max_sharpe_portfolio['sharpe_ratio']:.2f})"
        )

        plt.xlabel(
            'Annualized Volatility (%)',
            fontsize=VisualizationConstants.LABEL_FONTSIZE
        )
        plt.ylabel(
            'Annualized Return (%)',
            fontsize=VisualizationConstants.LABEL_FONTSIZE
        )
        plt.title(
            'Efficient Frontier - Cryptocurrency Portfolio Optimization',
            fontsize=VisualizationConstants.TITLE_FONTSIZE,
            fontweight='bold'
        )
        plt.legend(
            loc='best',
            fontsize=VisualizationConstants.LEGEND_FONTSIZE
        )
        plt.grid(True, alpha=0.3)

        # Format as percentage
        plt.gca().xaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, _: f'{x:.1%}')
        )
        plt.gca().yaxis.set_major_formatter(
            plt.FuncFormatter(lambda y, _: f'{y:.1%}')
        )

        plt.tight_layout()

        return PortfolioVisualizer._create_buffer_image(save_path)

    @staticmethod
    def plot_portfolio_allocation(
        weights: Dict[str, float],
        save_path: Optional[str] = None
    ) -> io.BytesIO:
        """
        Plot portfolio allocation as a pie chart

        Args:
            weights: Dictionary of asset weights
            save_path: Optional path to save the figure

        Returns:
            BytesIO buffer containing the image
        """
        assets = list(weights.keys())
        values = list(weights.values())

        # Filter out very small allocations
        from config.constants import PortfolioConstants
        filtered = [
            (a, w) for a, w in zip(assets, values)
            if w > PortfolioConstants.MIN_DISPLAY_WEIGHT
        ]
        if not filtered:
            filtered = [(a, w) for a, w in zip(assets, values)]

        assets_filtered = [item[0] for item in filtered]
        values_filtered = [item[1] for item in filtered]

        fig, ax = plt.subplots(figsize=VisualizationConstants.ALLOCATION_FIGSIZE)

        colors = plt.cm.Set3(
            np.linspace(0, 1, len(assets_filtered))
        )
        wedges, texts, autotexts = ax.pie(
            values_filtered,
            labels=assets_filtered,
            autopct='%1.1f%%',
            colors=colors,
            startangle=VisualizationConstants.ALLOCATION_START_ANGLE,
            textprops={
                'fontsize': VisualizationConstants.TICK_LABEL_FONTSIZE
            }
        )

        # Enhance text visibility
        for autotext in autotexts:
            autotext.set_color('black')
            autotext.set_fontweight('bold')

        plt.title(
            'Portfolio Allocation',
            fontsize=VisualizationConstants.TITLE_FONTSIZE,
            fontweight='bold',
            pad=20
        )
        plt.tight_layout()

        return PortfolioVisualizer._create_buffer_image(save_path)

    @staticmethod
    def plot_correlation_heatmap(
        corr_matrix: pd.DataFrame,
        save_path: Optional[str] = None
    ) -> io.BytesIO:
        """
        Plot correlation matrix as a heatmap

        Args:
            corr_matrix: Correlation matrix DataFrame
            save_path: Optional path to save the figure

        Returns:
            BytesIO buffer containing the image
        """
        fig, ax = plt.subplots(figsize=VisualizationConstants.HEATMAP_FIGSIZE)

        im = ax.imshow(
            corr_matrix.values,
            cmap=VisualizationConstants.HEATMAP_COLORMAP,
            aspect='auto',
            vmin=VisualizationConstants.HEATMAP_VMIN,
            vmax=VisualizationConstants.HEATMAP_VMAX
        )

        # Set ticks
        ax.set_xticks(range(len(corr_matrix.columns)))
        ax.set_yticks(range(len(corr_matrix.index)))
        ax.set_xticklabels(corr_matrix.columns, rotation=45, ha='right')
        ax.set_yticklabels(corr_matrix.index)

        # Add colorbar
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Correlation', rotation=270, labelpad=20)

        # Add text annotations
        for i in range(len(corr_matrix.index)):
            for j in range(len(corr_matrix.columns)):
                ax.text(
                    j, i, f'{corr_matrix.iloc[i, j]:.2f}',
                    ha='center',
                    va='center',
                    color='black',
                    fontsize=VisualizationConstants.ANNOTATION_FONTSIZE
                )

        plt.title(
            'Asset Correlation Matrix',
            fontsize=VisualizationConstants.TITLE_FONTSIZE,
            fontweight='bold',
            pad=20
        )
        plt.tight_layout()

        return PortfolioVisualizer._create_buffer_image(save_path)

    @staticmethod
    def plot_risk_return_scatter(
        frontier: List[Dict],
        selected_portfolio: Dict,
        save_path: Optional[str] = None
    ) -> io.BytesIO:
        """
        Plot risk-return scatter with selected portfolio highlighted

        Args:
            frontier: List of portfolios on the efficient frontier
            selected_portfolio: The selected/optimal portfolio
            save_path: Optional path to save the figure

        Returns:
            BytesIO buffer containing the image
        """
        volatilities = [p['volatility'] for p in frontier]
        returns = [p['return'] for p in frontier]

        fig, ax = plt.subplots(figsize=VisualizationConstants.FRONTIER_FIGSIZE)

        # Plot frontier
        ax.scatter(
            volatilities, returns,
            alpha=0.5,
            s=VisualizationConstants.FRONTIER_MARKER_SIZE,
            label='Efficient Portfolios',
            color='steelblue'
        )

        # Plot selected portfolio
        ax.scatter(
            selected_portfolio['volatility'],
            selected_portfolio['return'],
            marker='*',
            s=400,
            color='red',
            zorder=5,
            label=f"{selected_portfolio.get('type', 'Selected')} Portfolio"
        )

        ax.set_xlabel(
            'Annualized Volatility (%)',
            fontsize=VisualizationConstants.LABEL_FONTSIZE
        )
        ax.set_ylabel(
            'Annualized Return (%)',
            fontsize=VisualizationConstants.LABEL_FONTSIZE
        )
        ax.set_title(
            'Risk-Return Profile',
            fontsize=VisualizationConstants.TITLE_FONTSIZE,
            fontweight='bold'
        )
        ax.legend(
            loc='best',
            fontsize=VisualizationConstants.LEGEND_FONTSIZE
        )
        ax.grid(True, alpha=0.3)

        # Format axes
        ax.xaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, _: f'{x:.1%}')
        )
        ax.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda y, _: f'{y:.1%}')
        )

        plt.tight_layout()

        return PortfolioVisualizer._create_buffer_image(save_path)
