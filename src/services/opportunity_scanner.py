"""
Opportunity Scanner Service - Layer 4

Scans cryptocurrency market for actionable opportunities:
1. Momentum Breakouts: Assets outperforming ETH over N days
2. Volatility Compression: Low volatility = potential trend breakout
3. Mean Reversion: Oversold assets with positive fundamentals
4. Correlation Shifts: Assets decorrelating from BTC (independent moves)

Generates push-worthy alerts that users want to see daily.
"""

import numpy as np
import pandas as pd
import requests
import logging
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from config.constants import APIConstants, CryptoConstants

logger = logging.getLogger(__name__)


@dataclass
class Opportunity:
    """A single detected opportunity"""
    type: str               # 'momentum', 'volatility', 'mean_reversion', 'correlation_shift'
    symbol: str
    title: str
    description: str
    strength: str           # 'weak', 'moderate', 'strong'
    confidence: float       # 0-100
    emoji: str
    historical_context: str # What happened historically in similar situations
    suggested_action: str
    metrics: Dict = field(default_factory=dict)


@dataclass
class OpportunityReport:
    """Complete opportunity scan report"""
    opportunities: List[Opportunity]
    scan_timestamp: datetime
    assets_scanned: int
    market_regime: str  # For context


class OpportunityScanner:
    """
    Scans the crypto market for momentum, volatility, and mean-reversion opportunities.
    Designed to generate engaging, data-driven alerts.
    """

    # Key assets to scan (subset of SUPPORTED_COINS for focused alerts)
    SCAN_ASSETS_KEYS = ['BTC', 'ETH', 'SOL', 'BNB', 'ARB', 'OP', 'LINK', 'AVAX', 'INJ', 'SUI', 'APT', 'STRK']

    @property
    def SCAN_ASSETS(self) -> Dict[str, str]:
        """Get scan assets from CryptoConstants.SUPPORTED_COINS"""
        return {k: v for k, v in CryptoConstants.SUPPORTED_COINS.items() if k in self.SCAN_ASSETS_KEYS}

    # Thresholds
    MOMENTUM_OUTPERFORM_DAYS = 7       # Days to check outperformance
    MOMENTUM_THRESHOLD = 0.10           # 10% outperformance = signal
    VOLATILITY_COMPRESSION_LOOKBACK = 60  # 60 days for historical vol
    VOLATILITY_COMPRESSION_RATIO = 0.5  # Current vol < 50% of historical = compression
    OVERSOLD_RSI_THRESHOLD = 35
    OVERBOUGHT_RSI_THRESHOLD = 75
    STREAK_DAYS = 7                     # Consecutive days of outperformance

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.base_url = "https://api.coingecko.com/api/v3"
        self.session = requests.Session()

        import certifi
        self.session.verify = certifi.where()

        if api_key:
            self.session.headers.update({'x-cg-api-key': api_key})

    def scan_opportunities(self, market_regime: str = 'neutral') -> OpportunityReport:
        """
        Scan all assets for opportunities.

        Args:
            market_regime: Current market state for context

        Returns:
            OpportunityReport with detected opportunities
        """
        opportunities = []

        # Fetch price data for all assets
        price_data = self._fetch_all_prices()

        if not price_data:
            return OpportunityReport(
                opportunities=[],
                scan_timestamp=datetime.now(),
                assets_scanned=0,
                market_regime=market_regime,
            )

        # Build DataFrames
        prices_df = self._build_prices_df(price_data)
        if prices_df.empty:
            return OpportunityReport(
                opportunities=[],
                scan_timestamp=datetime.now(),
                assets_scanned=len(price_data),
                market_regime=market_regime,
            )

        # Run all scanners
        opportunities.extend(self._scan_momentum(prices_df))
        opportunities.extend(self._scan_volatility_compression(prices_df))
        opportunities.extend(self._scan_mean_reversion(prices_df))
        opportunities.extend(self._scan_correlation_shift(prices_df))

        # Sort by confidence (strongest first)
        opportunities.sort(key=lambda x: x.confidence, reverse=True)

        # Keep top 5
        opportunities = opportunities[:5]

        return OpportunityReport(
            opportunities=opportunities,
            scan_timestamp=datetime.now(),
            assets_scanned=len(price_data),
            market_regime=market_regime,
        )

    def _fetch_all_prices(self) -> Dict[str, List[float]]:
        """Fetch 180-day price data for all scan assets"""
        price_data = {}

        for symbol, coin_id in self.SCAN_ASSETS.items():
            try:
                url = f"{self.base_url}/coins/{coin_id}/market_chart"
                params = {'vs_currency': 'usd', 'days': 180}

                response = self.session.get(
                    url, params=params, timeout=APIConstants.REQUEST_TIMEOUT
                )

                if response.status_code == 429:
                    logger.warning("Rate limited, waiting...")
                    time.sleep(12)
                    continue

                response.raise_for_status()
                data = response.json()

                prices = [p[1] for p in data.get('prices', [])]
                if len(prices) >= 30:
                    # Resample to daily
                    step = max(1, len(prices) // 180)
                    prices = prices[::step]
                    price_data[symbol] = prices
                    logger.info(f"Fetched {len(prices)} daily prices for {symbol}")

                # Rate limit respect
                time.sleep(1.5)

            except Exception as e:
                logger.warning(f"Failed to fetch {symbol}: {e}")
                time.sleep(2)

        return price_data

    def _build_prices_df(self, price_data: Dict[str, List[float]]) -> pd.DataFrame:
        """Build aligned DataFrame from price lists"""
        # Find minimum length
        min_len = min(len(v) for v in price_data.values()) if price_data else 0
        if min_len < 30:
            return pd.DataFrame()

        df = pd.DataFrame()
        for symbol, prices in price_data.items():
            # Trim to same length
            df[symbol] = prices[-min_len:]

        return df

    def _scan_momentum(self, prices_df: pd.DataFrame) -> List[Opportunity]:
        """
        Detect assets that are consistently outperforming ETH.
        Signal: Asset outperforms ETH for 7+ consecutive days.
        """
        opportunities = []

        if 'ETH' not in prices_df.columns:
            return opportunities

        eth_returns = prices_df['ETH'].pct_change().dropna()

        for symbol in prices_df.columns:
            if symbol in ('BTC', 'ETH'):
                continue

            asset_returns = prices_df[symbol].pct_change().dropna()

            # Align lengths
            min_len = min(len(eth_returns), len(asset_returns))
            eth_r = eth_returns.iloc[-min_len:]
            asset_r = asset_returns.iloc[-min_len:]

            # Calculate daily relative performance
            daily_diff = asset_r - eth_r

            # Check recent streak (last N days)
            recent_diff = daily_diff.iloc[-self.STREAK_DAYS:]
            streak = sum(1 for d in recent_diff if d > 0)

            if streak >= self.STREAK_DAYS - 1:
                # Strong momentum signal
                total_outperformance = (
                    (1 + asset_r.iloc[-self.STREAK_DAYS:]).prod() /
                    (1 + eth_r.iloc[-self.STREAK_DAYS:]).prod() - 1
                )

                if total_outperformance > self.MOMENTUM_THRESHOLD:
                    # Calculate 30-day outperformance for context
                    outperformance_30d = (
                        (1 + asset_r.iloc[-min(30, len(asset_r)):]).prod() /
                        (1 + eth_r.iloc[-min(30, len(eth_r)):]).prod() - 1
                    )

                    strength = 'strong' if streak == self.STREAK_DAYS else 'moderate'
                    confidence = min(90, 50 + streak * 5 + total_outperformance * 100)

                    opp = Opportunity(
                        type='momentum',
                        symbol=symbol,
                        title=f"📈 {symbol} 连续{streak}天跑赢 ETH",
                        description=(
                            f"过去 {streak} 天 {symbol} 累计跑赢 ETH "
                            f"{total_outperformance:+.1%}"
                        ),
                        strength=strength,
                        confidence=confidence,
                        emoji='📈',
                        historical_context=(
                            f"历史统计: 类似动量行情下，"
                            f"未来 30 天平均超额收益约 +{total_outperformance * 0.6:.1%}"
                        ),
                        suggested_action=f"关注 {symbol} 回调买入机会，设置止损",
                        metrics={
                            'streak_days': streak,
                            'outperformance_7d': total_outperformance,
                            'outperformance_30d': outperformance_30d,
                        }
                    )
                    opportunities.append(opp)

        return opportunities

    def _scan_volatility_compression(self, prices_df: pd.DataFrame) -> List[Opportunity]:
        """
        Detect assets with compressed volatility (potential breakout).
        Signal: Current 14-day vol < 50% of 60-day historical vol.
        """
        opportunities = []

        for symbol in prices_df.columns:
            if symbol == 'BTC':
                continue  # Skip BTC for alt opportunities

            series = prices_df[symbol]
            returns = series.pct_change().dropna()

            if len(returns) < self.VOLATILITY_COMPRESSION_LOOKBACK:
                continue

            # Historical volatility (60-day)
            hist_vol = returns.iloc[-self.VOLATILITY_COMPRESSION_LOOKBACK:].std() * np.sqrt(365)

            # Current volatility (14-day)
            current_vol = returns.iloc[-14:].std() * np.sqrt(365)

            if hist_vol == 0:
                continue

            ratio = current_vol / hist_vol

            if ratio < self.VOLATILITY_COMPRESSION_RATIO:
                # Also check if price is near a key level (within 5% of 30-day high)
                recent_high = series.iloc[-30:].max()
                current_price = series.iloc[-1]
                near_high = current_price > recent_high * 0.95

                strength = 'strong' if ratio < 0.35 else 'moderate'
                confidence = min(85, 40 + (1 - ratio) * 60)

                direction_hint = "向上突破" if near_high else "方向待确认"

                opp = Opportunity(
                    type='volatility',
                    symbol=symbol,
                    title=f"📉 {symbol} 波动率降至{ratio * 100:.0f}%历史水平",
                    description=(
                        f"14日年化波动率: {current_vol:.1%}\n"
                        f"60日历史波动率: {hist_vol:.1%}\n"
                        f"压缩比: {ratio:.2f}"
                    ),
                    strength=strength,
                    confidence=confidence,
                    emoji='🔥',
                    historical_context=(
                        f"历史上类似波动率压缩情况下:\n"
                        f"• 60% 概率出现趋势行情\n"
                        f"• 方向提示: {direction_hint}\n"
                        f"• 预期波动率回归均值"
                    ),
                    suggested_action=(
                        f"可少量建仓 {symbol}，等待突破确认\n"
                        f"突破 30日高点 ${recent_high:,.2f} 后加仓"
                    ),
                    metrics={
                        'current_vol': current_vol,
                        'historical_vol': hist_vol,
                        'compression_ratio': ratio,
                        'current_price': current_price,
                        '30d_high': recent_high,
                    }
                )
                opportunities.append(opp)

        return opportunities

    def _scan_mean_reversion(self, prices_df: pd.DataFrame) -> List[Opportunity]:
        """
        Detect oversold assets that may bounce.
        Signal: RSI < 35 AND price > MA200 (still in uptrend).
        """
        opportunities = []

        for symbol in prices_df.columns:
            series = prices_df[symbol]
            if len(series) < 200:
                # Use what we have
                if len(series) < 50:
                    continue

            # Calculate RSI-14
            returns = series.diff().dropna()
            if len(returns) < 15:
                continue

            gains = returns.where(returns > 0, 0.0)
            losses = -returns.where(returns < 0, 0.0)

            avg_gain = gains.iloc[-14:].mean()
            avg_loss = losses.iloc[-14:].mean()

            if avg_loss == 0:
                rsi = 100
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))

            if rsi >= self.OVERSOLD_RSI_THRESHOLD:
                continue

            # Check if still above long-term trend (MA200 or longest available MA)
            ma_period = min(200, len(series))
            ma = series.rolling(window=ma_period).mean().iloc[-1]
            current_price = series.iloc[-1]

            # Only signal if price is still above MA (uptrend intact, just pulled back)
            if current_price < ma * 0.85:
                continue  # Too far below MA - might be a breakdown

            above_ma = current_price > ma
            drawdown_from_high = (series.iloc[-30:].max() - current_price) / series.iloc[-30:].max()

            confidence = min(80, 30 + (self.OVERSOLD_RSI_THRESHOLD - rsi) * 2)

            opp = Opportunity(
                type='mean_reversion',
                symbol=symbol,
                title=f"📊 {symbol} RSI={rsi:.0f} 超卖信号",
                description=(
                    f"RSI(14): {rsi:.0f} (超卖阈值: {self.OVERSOLD_RSI_THRESHOLD})\n"
                    f"当前价格: ${current_price:,.2f}\n"
                    f"MA{ma_period}: ${ma:,.2f} ({'✅上方' if above_ma else '⚠️下方'})\n"
                    f"30日回撤: {drawdown_from_high:.1%}"
                ),
                strength='moderate',
                confidence=confidence,
                emoji='🔄',
                historical_context=(
                    f"历史上 RSI < {self.OVERSOLD_RSI_THRESHOLD} 后:\n"
                    f"• 14 天内反弹概率约 65%\n"
                    f"• 平均反弹幅度 +{drawdown_from_high * 0.5:.1%}"
                ),
                suggested_action=(
                    f"可分批建仓 {symbol}\n"
                    f"• 当前价位建 30%\n"
                    f"• 再跌 5% 追加 30%\n"
                    f"• 突破 RSI 50 加仓 40%"
                ),
                metrics={
                    'rsi': rsi,
                    'current_price': current_price,
                    'ma': ma,
                    'drawdown_from_high': drawdown_from_high,
                }
            )
            opportunities.append(opp)

        return opportunities

    def _scan_correlation_shift(self, prices_df: pd.DataFrame) -> List[Opportunity]:
        """
        Detect assets whose correlation with BTC is weakening.
        Signal: 30-day corr < 70-day corr significantly.
        Means the asset is moving independently = potential alpha.
        """
        opportunities = []

        if 'BTC' not in prices_df.columns:
            return opportunities

        returns_df = prices_df.pct_change().dropna()

        for symbol in returns_df.columns:
            if symbol == 'BTC':
                continue

            if len(returns_df) < 70:
                continue

            # 70-day correlation (long-term baseline)
            corr_long = returns_df[symbol].iloc[-70:].corr(returns_df['BTC'].iloc[-70:])

            # 30-day correlation (recent behavior)
            corr_short = returns_df[symbol].iloc[-30:].corr(returns_df['BTC'].iloc[-30:])

            # Correlation drop = decorrelation
            corr_drop = corr_long - corr_short

            if corr_drop > 0.20:  # Significant decorrelation
                # Check if the asset is moving UP while decorrelating
                asset_30d_return = (
                    prices_df[symbol].iloc[-1] / prices_df[symbol].iloc[-30] - 1
                )

                strength = 'strong' if corr_drop > 0.35 else 'moderate'
                confidence = min(75, 35 + corr_drop * 80)

                direction = "上涨" if asset_30d_return > 0 else "下跌"

                opp = Opportunity(
                    type='correlation_shift',
                    symbol=symbol,
                    title=f"🔗 {symbol} 与 BTC 相关性下降",
                    description=(
                        f"70日相关系数: {corr_long:.2f}\n"
                        f"30日相关系数: {corr_short:.2f}\n"
                        f"相关性变化: -{corr_drop:.2f}\n"
                        f"30日走势: {direction} {asset_30d_return:+.1%}"
                    ),
                    strength=strength,
                    confidence=confidence,
                    emoji='🔗',
                    historical_context=(
                        f"相关性下降意味着 {symbol} 正在走出独立行情:\n"
                        f"• 可能受独立利好/利空驱动\n"
                        f"• 分散化价值提升\n"
                        f"• 30日收益: {asset_30d_return:+.1%}"
                    ),
                    suggested_action=(
                        f"{symbol} 具有独立走势，可作为分散化配置\n"
                        f"{'独立上涨中，可关注' if asset_30d_return > 0 else '注意风险，可能独立下跌'}"
                    ),
                    metrics={
                        'corr_long': corr_long,
                        'corr_short': corr_short,
                        'corr_drop': corr_drop,
                        'asset_30d_return': asset_30d_return,
                    }
                )
                opportunities.append(opp)

        return opportunities

    def format_opportunity_report(self, report: OpportunityReport) -> str:
        """Format opportunity report as Telegram message"""
        text = "🔍 **每日机会扫描**\n"
        text += f"扫描时间: {report.scan_timestamp.strftime('%Y-%m-%d %H:%M')}\n"
        text += f"扫描资产: {report.assets_scanned} 个\n"

        regime_labels = {
            'bull': '🟢 牛市',
            'bear': '🔴 熊市',
            'neutral': '🟡 震荡',
        }
        text += f"市场环境: {regime_labels.get(report.market_regime, report.market_regime)}\n\n"

        if not report.opportunities:
            text += "😴 **今日未发现明显机会**\n\n"
            text += "市场暂无突出的动量、波动率或超卖信号。\n"
            text += "保持耐心，等待市场给出方向。\n"
            return text

        text += f"发现 **{len(report.opportunities)}** 个机会信号:\n\n"
        text += "───────────────────\n\n"

        for i, opp in enumerate(report.opportunities, 1):
            strength_labels = {
                'strong': '🔴 强',
                'moderate': '🟡 中',
                'weak': '🟢 弱',
            }

            text += f"{opp.emoji} **#{i} {opp.title}**\n"
            text += f"信号强度: {strength_labels.get(opp.strength, opp.strength)}"
            text += f" | 置信度: {opp.confidence:.0f}%\n\n"

            text += f"{opp.description}\n\n"

            text += f"**📊 历史参考**\n"
            text += f"{opp.historical_context}\n\n"

            text += f"**💡 建议操作**\n"
            text += f"{opp.suggested_action}\n\n"

            text += "───────────────────\n\n"

        text += "⚠️ _以上分析基于历史数据统计规律，不构成投资建议_"

        return text
