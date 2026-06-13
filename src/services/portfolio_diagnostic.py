"""
Portfolio Diagnostic Service

Provides comprehensive portfolio analysis including:
- Asset allocation breakdown
- Concentration risk assessment
- Exposure analysis (ETH/Altcoin/Stablecoin)
- Stress testing
- Drawdown estimation
"""

import logging
from typing import Dict, List, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class PortfolioDiagnostic:
    """Complete portfolio diagnostic report"""
    total_value: float
    holdings: Dict[str, float]
    
    # Allocation analysis
    eth_percentage: float
    altcoin_percentage: float
    stablecoin_percentage: float
    
    # Risk metrics
    max_single_asset_pct: float
    max_single_asset_name: str
    concentration_risk: str  # Low/Medium/High/Critical
    
    # Stress test results
    eth_drop_20pct_loss: float
    eth_drop_50pct_loss: float
    
    # Health score (0-100)
    health_score: float
    recommendations: List[str]


class PortfolioDiagnosticService:
    """Service to analyze and diagnose portfolio health"""
    
    # Asset classification
    STABLECOINS = {'USDT', 'USDC', 'DAI', 'BUSD', 'TUSD', 'FRAX', 'LUSD'}
    ETH_VARIANTS = {'ETH', 'WETH', 'STETH', 'RETH', 'CBETH'}
    
    def __init__(self):
        pass
    
    def classify_asset(self, symbol: str) -> str:
        """Classify asset into category
        
        Returns:
            'stablecoin', 'eth', or 'altcoin'
        """
        symbol_upper = symbol.upper()
        
        if symbol_upper in self.STABLECOINS:
            return 'stablecoin'
        elif symbol_upper in self.ETH_VARIANTS:
            return 'eth'
        else:
            return 'altcoin'
    
    def calculate_allocation_breakdown(
        self,
        holdings: Dict[str, float]
    ) -> Tuple[float, float, float]:
        """Calculate ETH/Altcoin/Stablecoin allocation
        
        Args:
            holdings: {symbol: USD_value}
            
        Returns:
            (eth_pct, altcoin_pct, stablecoin_pct)
        """
        total_value = sum(holdings.values())
        if total_value == 0:
            return 0.0, 0.0, 0.0
        
        eth_value = 0
        altcoin_value = 0
        stablecoin_value = 0
        
        for symbol, value in holdings.items():
            category = self.classify_asset(symbol)
            if category == 'eth':
                eth_value += value
            elif category == 'stablecoin':
                stablecoin_value += value
            else:
                altcoin_value += value
        
        eth_pct = (eth_value / total_value) * 100
        altcoin_pct = (altcoin_value / total_value) * 100
        stablecoin_pct = (stablecoin_value / total_value) * 100
        
        return eth_pct, altcoin_pct, stablecoin_pct
    
    def assess_concentration_risk(
        self,
        holdings: Dict[str, float]
    ) -> Tuple[float, str, str]:
        """Assess portfolio concentration risk
        
        Args:
            holdings: {symbol: USD_value}
            
        Returns:
            (max_percentage, max_asset_name, risk_level)
        """
        total_value = sum(holdings.values())
        if total_value == 0:
            return 0.0, "", "Low"
        
        # Find largest position
        max_asset = max(holdings.items(), key=lambda x: x[1])
        max_asset_name = max_asset[0]
        max_percentage = (max_asset[1] / total_value) * 100
        
        # Determine risk level
        if max_percentage > 80:
            risk_level = "Critical"
        elif max_percentage > 60:
            risk_level = "High"
        elif max_percentage > 40:
            risk_level = "Medium"
        else:
            risk_level = "Low"
        
        return max_percentage, max_asset_name, risk_level
    
    def run_stress_tests(
        self,
        holdings: Dict[str, float],
        eth_percentage: float
    ) -> Tuple[float, float]:
        """Run stress tests on portfolio
        
        Args:
            holdings: {symbol: USD_value}
            eth_percentage: Current ETH allocation percentage
            
        Returns:
            (loss_if_eth_drops_20pct, loss_if_eth_drops_50pct)
        """
        total_value = sum(holdings.values())
        
        # Calculate ETH value
        eth_value = total_value * (eth_percentage / 100)
        
        # Stress test scenarios
        loss_20pct = eth_value * 0.20
        loss_50pct = eth_value * 0.50
        
        return loss_20pct, loss_50pct
    
    def calculate_health_score(
        self,
        eth_pct: float,
        stablecoin_pct: float,
        concentration_risk: str
    ) -> float:
        """Calculate portfolio health score (0-100)
        
        Scoring criteria:
        - Diversification (40 points)
        - Stablecoin buffer (30 points)
        - Risk management (30 points)
        
        Args:
            eth_pct: ETH allocation percentage
            stablecoin_pct: Stablecoin allocation percentage
            concentration_risk: Risk level string
            
        Returns:
            Health score (0-100)
        """
        score = 0.0
        
        # Factor 1: Diversification (40 points)
        # Ideal: No single asset > 50%
        if eth_pct < 50:
            score += 40  # Well diversified
        elif eth_pct < 70:
            score += 25  # Moderate concentration
        elif eth_pct < 90:
            score += 10  # High concentration
        else:
            score += 0   # Extreme concentration
        
        # Factor 2: Stablecoin buffer (30 points)
        # Ideal: 10-30% stablecoins for flexibility
        if 10 <= stablecoin_pct <= 30:
            score += 30  # Optimal buffer
        elif 5 <= stablecoin_pct < 10:
            score += 20  # Some buffer
        elif stablecoin_pct > 30:
            score += 15  # Too conservative (but safe)
        else:
            score += 5   # No buffer
        
        # Factor 3: Risk management (30 points)
        risk_scores = {
            "Low": 30,
            "Medium": 20,
            "High": 10,
            "Critical": 0
        }
        score += risk_scores.get(concentration_risk, 0)
        
        return min(score, 100)  # Cap at 100
    
    def generate_recommendations(
        self,
        eth_pct: float,
        stablecoin_pct: float,
        concentration_risk: str,
        max_asset_name: str
    ) -> List[str]:
        """Generate actionable recommendations
        
        Args:
            eth_pct: ETH allocation percentage
            stablecoin_pct: Stablecoin allocation percentage
            concentration_risk: Risk level
            max_asset_name: Largest holding
            
        Returns:
            List of recommendation strings
        """
        recommendations = []
        
        # ETH concentration warning
        if eth_pct > 80:
            recommendations.append(
                f"⚠️ **{max_asset_name} 过度集中**: 占比 {eth_pct:.1f}%\n"
                f"   建议分散到 2-3 个优质资产"
            )
        elif eth_pct > 60:
            recommendations.append(
                f"💡 **{max_asset_name} 占比较高**: {eth_pct:.1f}%\n"
                f"   考虑配置部分稳定币或优质山寨币"
            )
        
        # Stablecoin buffer recommendation
        if stablecoin_pct < 5:
            recommendations.append(
                f"💰 **稳定币储备不足**: 仅 {stablecoin_pct:.1f}%\n"
                f"   建议保留 10-20% USDT 用于抄底和应对波动"
            )
        elif stablecoin_pct > 50:
            recommendations.append(
                f"🛡️ **稳定币比例过高**: {stablecoin_pct:.1f}%\n"
                f"   牛市可能踏空，考虑适度配置优质资产"
            )
        
        # Concentration risk warning
        if concentration_risk in ["High", "Critical"]:
            recommendations.append(
                f"🔴 **集中度风险**: {concentration_risk}\n"
                f"   单一资产风险过大，建议多元化配置"
            )
        
        # General advice
        if len(recommendations) == 0:
            recommendations.append("✅ **组合健康**: 资产配置较为合理")
        
        return recommendations
    
    def diagnose_portfolio(
        self,
        holdings: Dict[str, float]
    ) -> PortfolioDiagnostic:
        """Perform complete portfolio diagnosis
        
        Args:
            holdings: {symbol: USD_value}
            
        Returns:
            PortfolioDiagnostic object with full analysis
        """
        total_value = sum(holdings.values())
        
        # Calculate allocation breakdown
        eth_pct, altcoin_pct, stablecoin_pct = self.calculate_allocation_breakdown(holdings)
        
        # Assess concentration risk
        max_pct, max_asset, risk_level = self.assess_concentration_risk(holdings)
        
        # Run stress tests
        loss_20pct, loss_50pct = self.run_stress_tests(holdings, eth_pct)
        
        # Calculate health score
        health_score = self.calculate_health_score(
            eth_pct, stablecoin_pct, risk_level
        )
        
        # Generate recommendations
        recommendations = self.generate_recommendations(
            eth_pct, stablecoin_pct, risk_level, max_asset
        )
        
        return PortfolioDiagnostic(
            total_value=total_value,
            holdings=holdings,
            eth_percentage=eth_pct,
            altcoin_percentage=altcoin_pct,
            stablecoin_percentage=stablecoin_pct,
            max_single_asset_pct=max_pct,
            max_single_asset_name=max_asset,
            concentration_risk=risk_level,
            eth_drop_20pct_loss=loss_20pct,
            eth_drop_50pct_loss=loss_50pct,
            health_score=health_score,
            recommendations=recommendations
        )
    
    def format_diagnostic_report(
        self,
        diagnostic: PortfolioDiagnostic,
        user_id: int = None
    ) -> str:
        """Format diagnostic as readable Telegram message
        
        Args:
            diagnostic: PortfolioDiagnostic object
            user_id: Optional user ID for i18n
            
        Returns:
            Formatted message string
        """
        # Header with health score
        score_emoji = "🟢" if diagnostic.health_score >= 70 else \
                     "🟡" if diagnostic.health_score >= 40 else "🔴"
        
        report = f"{score_emoji} **钱包体检报告**\n\n"
        report += f"**健康评分**: {diagnostic.health_score:.0f}/100\n\n"
        
        # Total value
        report += f"💰 **总资产**: ${diagnostic.total_value:,.2f}\n\n"
        
        # Allocation breakdown
        report += "**📊 资产分布:**\n"
        report += f"• ETH及衍生: {diagnostic.eth_percentage:.1f}%\n"
        report += f"• 山寨币: {diagnostic.altcoin_percentage:.1f}%\n"
        report += f"• 稳定币: {diagnostic.stablecoin_percentage:.1f}%\n\n"
        
        # Concentration risk
        risk_emoji = {
            "Low": "🟢",
            "Medium": "🟡",
            "High": "🟠",
            "Critical": "🔴"
        }.get(diagnostic.concentration_risk, "⚪")
        
        report += f"**⚠️ 集中度风险**: {risk_emoji} {diagnostic.concentration_risk}\n"
        report += f"• 最大持仓: {diagnostic.max_single_asset_name} ({diagnostic.max_single_asset_pct:.1f}%)\n\n"
        
        # Stress test results
        report += "**🔮 压力测试:**\n"
        report += f"• 如果 ETH 下跌 20%: 预计亏损 ${diagnostic.eth_drop_20pct_loss:,.2f}\n"
        report += f"• 如果 ETH 下跌 50%: 预计亏损 ${diagnostic.eth_drop_50pct_loss:,.2f}\n\n"
        
        # Recommendations
        report += "**💡 建议:**\n"
        for rec in diagnostic.recommendations:
            report += f"{rec}\n\n"
        
        # Footer
        report += "_此报告基于当前持仓快照，市场变化可能导致风险变化_"
        
        return report
