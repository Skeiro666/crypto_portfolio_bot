"""
Market State Detection Service - Layer 3

Analyzes user-specified crypto assets to determine overall market regime:
- Risk On (牛市): Majority of assets above key MAs, momentum positive
- Neutral (震荡): Mixed signals
- Risk Off (熊市): Majority below key MAs, momentum negative

Uses multiple timeframe analysis per asset:
- MA200 (long-term trend)
- MA50 (medium-term trend)
- RSI 14-day (momentum)
- Volatility regime (current vol vs historical avg)

BTC acts as the "market anchor" when present in the asset list.
"""

import numpy as np
import pandas as pd
import requests
import logging
import time
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from config.constants import APIConstants, CryptoConstants

logger = logging.getLogger(__name__)


@dataclass
class AssetTrend:
    """Trend analysis for a single asset"""
    symbol: str
    coin_id: str
    current_price: float
    ma200: float
    ma50: float
    rsi_14: float
    above_ma200: bool
    above_ma50: bool
    trend_direction: str  # 'up', 'down', 'sideways'
    volatility_regime: str  # 'low', 'normal', 'high'
    price_change_7d: float
    price_change_30d: float


@dataclass
class MarketState:
    """Complete market state assessment"""
    regime: str  # 'bull', 'neutral', 'bear'
    regime_label: str  # Display label
    confidence: float  # 0-100

    # All analyzed asset trends (replaces fixed btc/eth fields)
    trends: List[AssetTrend] = field(default_factory=list)

    # Derived signals
    risk_score: float = 0  # 0-100, higher = more risk-on
    recommendation: str = ""
    key_signals: List[str] = field(default_factory=list)

    timestamp: datetime = field(default_factory=datetime.now)

    # Backward compat helpers
    @property
    def btc_trend(self) -> Optional[AssetTrend]:
        return next((t for t in self.trends if t.symbol == 'BTC'), None)

    @property
    def eth_trend(self) -> Optional[AssetTrend]:
        return next((t for t in self.trends if t.symbol == 'ETH'), None)


class MarketStateDetector:
    """
    Detects market regime by analyzing user-specified assets' price action,
    moving averages, RSI, and volatility. BTC acts as anchor when present.
    """

    # Default assets when none specified
    DEFAULT_SYMBOLS = ['BTC', 'ETH']

    # Weight hierarchy: BTC is anchor, others contribute proportionally
    BTC_WEIGHT = 35       # BTC signals carry the most weight
    OTHER_ASSET_WEIGHT = 15  # Each non-BTC asset's contribution

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.base_url = "https://api.coingecko.com/api/v3"
        self.session = requests.Session()

        import certifi
        self.session.verify = certifi.where()

        if api_key:
            self.session.headers.update({'x-cg-api-key': api_key})

    def detect_market_state(self, symbols: Optional[List[str]] = None) -> MarketState:
        """
        Main entry point: fetch data and determine market state for given symbols.

        Args:
            symbols: List of crypto symbols to analyze.
                     If None, defaults to ['BTC', 'ETH'].

        Returns:
            MarketState with regime, trends, and recommendations
        """
        if not symbols:
            symbols = list(self.DEFAULT_SYMBOLS)

        # Analyze each asset
        trends: List[AssetTrend] = []
        for symbol in symbols:
            coin_id = self._resolve_coin_id(symbol)
            if not coin_id:
                logger.warning(f"Could not resolve coin_id for {symbol}, skipping")
                continue

            trend = self._analyze_asset(symbol, coin_id)
            if trend:
                trends.append(trend)

        if not trends:
            raise Exception(
                f"Failed to fetch data for any of: {', '.join(symbols)}. "
                "Please check symbol names and try again."
            )

        # Determine regime from all trends
        regime, confidence, risk_score, signals = self._determine_regime(trends)

        # Generate recommendation
        recommendation = self._generate_recommendation(regime, trends)

        regime_labels = {
            'bull': '🟢 牛市 (Risk On)',
            'neutral': '🟡 震荡 (Neutral)',
            'bear': '🔴 熊市 (Risk Off)',
        }

        return MarketState(
            regime=regime,
            regime_label=regime_labels.get(regime, regime),
            confidence=confidence,
            trends=trends,
            risk_score=risk_score,
            recommendation=recommendation,
            key_signals=signals,
        )

    def _resolve_coin_id(self, symbol: str) -> Optional[str]:
        """Resolve a symbol to its CoinGecko ID"""
        if symbol in CryptoConstants.SUPPORTED_COINS:
            return CryptoConstants.SUPPORTED_COINS[symbol]
        # Try lowercase lookup
        lower_map = {k.lower(): v for k, v in CryptoConstants.SUPPORTED_COINS.items()}
        if symbol.lower() in lower_map:
            return lower_map[symbol.lower()]
        # CoinGecko search fallback
        try:
            url = f"{self.base_url}/search"
            response = self.session.get(
                url, params={'query': symbol},
                timeout=APIConstants.REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()
            coins = data.get('coins', [])
            if coins:
                # Match by symbol
                for coin in coins:
                    if coin.get('symbol', '').upper() == symbol.upper():
                        return coin['id']
                return coins[0]['id']
        except Exception as e:
            logger.warning(f"CoinGecko search failed for {symbol}: {e}")
        return None

    def _analyze_asset(self, symbol: str, coin_id: str) -> Optional[AssetTrend]:
        """
        Fetch price data and calculate trend indicators for an asset.
        """
        try:
            prices = self._fetch_prices(coin_id, days=365)
            if prices is None or len(prices) < 50:
                logger.warning(
                    f"Insufficient data for {symbol}: "
                    f"{len(prices) if prices else 0} points"
                )
                return None

            price_series = pd.Series(prices)
            current_price = price_series.iloc[-1]

            # Moving averages
            ma200 = price_series.rolling(window=min(200, len(price_series))).mean().iloc[-1]
            ma50 = price_series.rolling(window=min(50, len(price_series))).mean().iloc[-1]

            # RSI-14
            rsi_14 = self._calculate_rsi(price_series, period=14)

            # Trend direction: compare MA50 vs MA200
            if ma50 > ma200 * 1.02:
                trend_direction = 'up'
            elif ma50 < ma200 * 0.98:
                trend_direction = 'down'
            else:
                trend_direction = 'sideways'

            # Volatility regime
            volatility_regime = self._assess_volatility(price_series)

            # Price changes
            change_7d = self._price_change(price_series, 7)
            change_30d = self._price_change(price_series, 30)

            return AssetTrend(
                symbol=symbol,
                coin_id=coin_id,
                current_price=current_price,
                ma200=ma200,
                ma50=ma50,
                rsi_14=rsi_14,
                above_ma200=current_price > ma200,
                above_ma50=current_price > ma50,
                trend_direction=trend_direction,
                volatility_regime=volatility_regime,
                price_change_7d=change_7d,
                price_change_30d=change_30d,
            )

        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}", exc_info=True)
            return None

    def _fetch_prices(self, coin_id: str, days: int = 365) -> Optional[List[float]]:
        """Fetch daily prices from CoinGecko"""
        try:
            url = f"{self.base_url}/coins/{coin_id}/market_chart"
            params = {'vs_currency': 'usd', 'days': days}

            if self.api_key:
                self.session.headers.update({'x-cg-api-key': self.api_key})

            response = self.session.get(
                url, params=params, timeout=APIConstants.REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()

            prices = [p[1] for p in data.get('prices', [])]

            # Resample to daily if needed
            if len(prices) > days * 1.5:
                step = len(prices) // days
                prices = prices[::step]

            # Rate limit courtesy delay
            time.sleep(1.5)

            return prices

        except Exception as e:
            logger.warning(f"Failed to fetch prices for {coin_id}: {e}")
            return None

    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> float:
        """Calculate RSI (Relative Strength Index)"""
        if len(prices) < period + 1:
            return 50.0  # Neutral default

        delta = prices.diff().dropna()
        gains = delta.where(delta > 0, 0.0)
        losses = -delta.where(delta < 0, 0.0)

        avg_gain = gains.rolling(window=period).mean().iloc[-1]
        avg_loss = losses.rolling(window=period).mean().iloc[-1]

        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return round(rsi, 1)

    def _assess_volatility(self, prices: pd.Series) -> str:
        """Assess volatility regime: low / normal / high"""
        if len(prices) < 30:
            return 'normal'

        # Current 14-day volatility
        returns = prices.pct_change().dropna()
        recent_vol = returns.iloc[-14:].std() * np.sqrt(365)

        # Historical 90-day average volatility
        if len(returns) >= 90:
            hist_vol = returns.iloc[-90:].std() * np.sqrt(365)
        else:
            hist_vol = returns.std() * np.sqrt(365)

        if hist_vol == 0:
            return 'normal'

        ratio = recent_vol / hist_vol

        if ratio < 0.6:
            return 'low'
        elif ratio > 1.5:
            return 'high'
        else:
            return 'normal'

    def _price_change(self, prices: pd.Series, days: int) -> float:
        """Calculate price change over N days"""
        if len(prices) < days + 1:
            return 0.0
        current = prices.iloc[-1]
        past = prices.iloc[-(days + 1)]
        if past == 0:
            return 0.0
        return (current - past) / past

    def _determine_regime(
        self,
        trends: List[AssetTrend],
    ) -> Tuple[str, float, float, List[str]]:
        """
        Determine market regime from a list of asset trends.

        BTC (if present) carries the highest weight as the market anchor.
        Other assets contribute equally.

        Returns:
            (regime, confidence, risk_score, key_signals)
        """
        signals = []
        score = 50  # Start neutral

        # Find BTC trend for anchor weighting
        btc_trend = next((t for t in trends if t.symbol == 'BTC'), None)
        other_trends = [t for t in trends if t.symbol != 'BTC']

        # --- BTC Signals (anchor - highest weight) ---
        if btc_trend:
            score += self._score_asset(btc_trend, self.BTC_WEIGHT, signals)

        # --- Other Assets Signals ---
        weight = self.OTHER_ASSET_WEIGHT if other_trends else self.BTC_WEIGHT
        for trend in other_trends:
            score += self._score_asset(trend, weight, signals)

        # --- Cross-asset relative signals ---
        if btc_trend and other_trends:
            for trend in other_trends:
                if trend.price_change_30d > btc_trend.price_change_30d * 1.5:
                    signals.append(
                        f"💡 {trend.symbol} 30天跑赢 BTC "
                        f"({trend.price_change_30d:+.1%} vs {btc_trend.price_change_30d:+.1%})"
                    )
                    score += 3

        # --- Determine regime ---
        score = max(0, min(100, score))

        if score >= 65:
            regime = 'bull'
            confidence = min(95, 50 + (score - 65) * 1.5)
        elif score <= 35:
            regime = 'bear'
            confidence = min(95, 50 + (35 - score) * 1.5)
        else:
            regime = 'neutral'
            confidence = 50 + abs(score - 50) * 1.0

        return regime, confidence, score, signals

    def _score_asset(
        self,
        trend: AssetTrend,
        weight: int,
        signals: List[str]
    ) -> int:
        """
        Score a single asset and append signals.

        Returns the score delta for this asset.
        """
        delta = 0
        sym = trend.symbol

        # MA200 position (40% of weight)
        ma200_w = int(weight * 0.4)
        if trend.above_ma200:
            delta += ma200_w
            signals.append(
                f"✅ {sym} ${trend.current_price:,.2f} > MA200 ${trend.ma200:,.2f}"
            )
        else:
            delta -= ma200_w
            signals.append(
                f"❌ {sym} ${trend.current_price:,.2f} < MA200 ${trend.ma200:,.2f}"
            )

        # MA50 position (25% of weight)
        ma50_w = int(weight * 0.25)
        if trend.above_ma50:
            delta += ma50_w
            signals.append(f"✅ {sym} > MA50 (中期趋势向上)")
        else:
            delta -= ma50_w
            signals.append(f"❌ {sym} < MA50 (中期趋势向下)")

        # RSI (20% of weight)
        rsi_w = int(weight * 0.2)
        if trend.rsi_14 > 70:
            delta += rsi_w
            signals.append(f"⚡ {sym} RSI={trend.rsi_14:.0f} (超买区)")
        elif trend.rsi_14 < 30:
            delta -= rsi_w
            signals.append(f"⚡ {sym} RSI={trend.rsi_14:.0f} (超卖区)")

        # Trend direction (15% of weight)
        dir_w = int(weight * 0.15)
        if trend.trend_direction == 'up':
            delta += dir_w
        elif trend.trend_direction == 'down':
            delta -= dir_w

        # Volatility (informational only)
        if trend.volatility_regime == 'low':
            signals.append(f"📉 {sym} 波动率压缩 (可能出现趋势行情)")
        elif trend.volatility_regime == 'high':
            signals.append(f"📊 {sym} 波动率扩张 (市场波动加大)")

        return delta

    def _generate_recommendation(
        self,
        regime: str,
        trends: List[AssetTrend],
    ) -> str:
        """Generate actionable recommendation based on regime and asset trends"""
        # Sort trends by 30d performance descending
        sorted_trends = sorted(trends, key=lambda t: t.price_change_30d, reverse=True)
        top_asset = sorted_trends[0].symbol if sorted_trends else ''
        bottom_asset = sorted_trends[-1].symbol if sorted_trends else ''

        # List non-stablecoin assets
        risk_assets = [t for t in trends if t.symbol not in ('USDT', 'USDC', 'DAI', 'BUSD')]
        stable_assets = [t for t in trends if t.symbol in ('USDT', 'USDC', 'DAI', 'BUSD')]

        if regime == 'bull':
            rec = "**建议**: 提高风险资产仓位\n"
            if risk_assets:
                top = risk_assets[0]
                rec += f"• {top.symbol} 表现最强，可加仓\n"
            if len(risk_assets) > 1:
                rec += f"• 山寨币可加仓 +10%\n"
            if stable_assets:
                rec += f"• {stable_assets[0].symbol} 减持\n"
            rec += "• 注意设置止盈位"

        elif regime == 'bear':
            rec = "**建议**: 降低风险敞口，增持稳定币\n"
            for t in risk_assets:
                rec += f"• {t.symbol} 建议减仓\n"
            if stable_assets:
                rec += f"• {stable_assets[0].symbol} 增持至 60%+\n"
            else:
                rec += "• 建议增持 USDT/USDC\n"
            rec += "• 等待企稳信号再加仓"

        else:
            rec = "**建议**: 保持均衡配置\n"
            if risk_assets:
                rec += f"• {risk_assets[0].symbol} 维持当前仓位\n"
            if stable_assets:
                rec += f"• {stable_assets[0].symbol} 保持 20-30%\n"
            else:
                rec += "• 稳定币保持 20-30%\n"
            if any(t.symbol == 'BTC' for t in trends):
                rec += "• 关注 BTC MA200 突破方向\n"
            rec += "• 逢大跌分批建仓"

        return rec

    def format_market_report(self, state: MarketState) -> str:
        """Format market state as Telegram message"""
        symbols_str = '/'.join(t.symbol for t in state.trends)

        report = f"📊 **市场状态分析**\n"
        report += f"分析标的: {symbols_str}\n\n"
        report += f"**整体判断**: {state.regime_label}\n"
        report += f"**置信度**: {state.confidence:.0f}%\n"
        report += f"**风险评分**: {state.risk_score:.0f}/100\n\n"

        report += "───────────────────\n\n"

        # Per-asset trend blocks
        for trend in state.trends:
            emoji = self._asset_emoji(trend.symbol)
            price_str = self._format_price(trend.current_price)
            ma200_str = self._format_price(trend.ma200)
            ma50_str = self._format_price(trend.ma50)

            report += f"{emoji} **{trend.symbol} 趋势分析**\n"
            report += f"当前价格: {price_str}\n"
            report += f"MA200: {ma200_str} ({'✅上方' if trend.above_ma200 else '❌下方'})\n"
            report += f"MA50: {ma50_str} ({'✅上方' if trend.above_ma50 else '❌下方'})\n"
            report += f"RSI(14): {trend.rsi_14:.0f}\n"
            report += f"趋势: {self._trend_emoji(trend.trend_direction)} {trend.trend_direction}\n"
            report += f"波动率: {self._vol_emoji(trend.volatility_regime)} {trend.volatility_regime}\n"
            report += f"7天涨跌: {trend.price_change_7d:+.1%}\n"
            report += f"30天涨跌: {trend.price_change_30d:+.1%}\n\n"

        # Key signals
        if state.key_signals:
            report += "───────────────────\n\n"
            report += "**🔔 关键信号**\n"
            for signal in state.key_signals:
                report += f"  {signal}\n"
            report += "\n"

        # Recommendation
        report += "───────────────────\n\n"
        report += f"💡 {state.recommendation}\n\n"

        report += f"_分析基于 {symbols_str} 的移动平均线和动量指标_"

        return report

    def _asset_emoji(self, symbol: str) -> str:
        """Return a recognizable emoji for common assets"""
        emojis = {
            'BTC': '₿',
            'ETH': 'Ξ',
            'SOL': '◎',
            'BNB': '🔶',
            'AVAX': '🔺',
            'MATIC': '🟣',
            'DOT': '⚪',
            'LINK': '🔗',
            'ADA': '🔵',
            'ARB': '🔷',
            'OP': '🔴',
            'UNI': '🦄',
            'AAVE': '👻',
            'DOGE': '🐕',
            'SHIB': '🐶',
            'PEPE': '🐸',
            'APT': '🟦',
            'SUI': '💧',
            'STRK': '⭐',
        }
        return emojis.get(symbol, '🪙')

    def _format_price(self, price: float) -> str:
        """Format price with smart decimal places"""
        if price >= 1000:
            return f"${price:,.0f}"
        elif price >= 1:
            return f"${price:,.2f}"
        elif price >= 0.01:
            return f"${price:.4f}"
        else:
            return f"${price:.8f}"

    def _trend_emoji(self, direction: str) -> str:
        return {'up': '📈', 'down': '📉', 'sideways': '➡️'}.get(direction, '❓')

    def _vol_emoji(self, regime: str) -> str:
        return {'low': '😴', 'normal': '📊', 'high': '🌊'}.get(regime, '❓')
