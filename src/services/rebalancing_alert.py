"""
Portfolio Rebalancing Alert Service

Monitors user portfolio deviation from target allocation and sends alerts
when deviation exceeds threshold.
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class DeviationAlert:
    """Represents a portfolio deviation alert"""
    user_id: int
    wallet_address: str
    current_holdings: Dict[str, float]
    target_weights: Dict[str, float]
    max_deviation: float  # Maximum deviation percentage
    deviated_assets: List[Dict]  # Assets that exceeded threshold
    timestamp: datetime


class RebalancingAlertService:
    """Service to monitor and send portfolio rebalancing alerts"""
    
    def __init__(self, db_store=None):
        self.db_store = db_store
        self.alert_threshold = 0.05  # 5% deviation threshold
        self.check_interval_hours = 24  # Check every 24 hours
    
    def calculate_portfolio_deviation(
        self,
        current_holdings: Dict[str, float],
        target_weights: Dict[str, float]
    ) -> Dict[str, float]:
        """Calculate deviation between current holdings and target weights
        
        Args:
            current_holdings: Current holdings in USD value {symbol: value}
            target_weights: Target portfolio weights {symbol: weight}
            
        Returns:
            Dictionary of deviations {symbol: deviation_percentage}
        """
        total_value = sum(current_holdings.values())
        if total_value == 0:
            return {}
        
        deviations = {}
        
        for symbol, target_weight in target_weights.items():
            # Calculate current weight
            current_value = current_holdings.get(symbol, 0)
            current_weight = current_value / total_value
            
            # Calculate deviation (absolute difference)
            deviation = abs(current_weight - target_weight)
            deviations[symbol] = deviation
        
        return deviations
    
    def check_rebalancing_needed(
        self,
        current_holdings: Dict[str, float],
        target_weights: Dict[str, float],
        threshold: float = None
    ) -> Optional[DeviationAlert]:
        """Check if portfolio needs rebalancing
        
        Args:
            current_holdings: Current holdings in USD value
            target_weights: Target portfolio weights
            threshold: Deviation threshold (default: 5%)
            
        Returns:
            DeviationAlert if rebalancing needed, None otherwise
        """
        if threshold is None:
            threshold = self.alert_threshold
        
        deviations = self.calculate_portfolio_deviation(
            current_holdings, target_weights
        )
        
        if not deviations:
            return None
        
        # Find assets that exceed threshold
        deviated_assets = []
        max_deviation = 0
        
        for symbol, deviation in deviations.items():
            if deviation > threshold:
                current_value = current_holdings.get(symbol, 0)
                total_value = sum(current_holdings.values())
                current_weight = current_value / total_value if total_value > 0 else 0
                target_weight = target_weights.get(symbol, 0)
                
                deviated_assets.append({
                    'symbol': symbol,
                    'current_weight': current_weight,
                    'target_weight': target_weight,
                    'deviation': deviation,
                    'current_value': current_value,
                    'direction': 'overweight' if current_weight > target_weight else 'underweight'
                })
                
                max_deviation = max(max_deviation, deviation)
        
        # If no assets exceed threshold, no alert needed
        if not deviated_assets:
            return None
        
        # Create alert
        alert = DeviationAlert(
            user_id=0,  # Will be set by caller
            wallet_address="",  # Will be set by caller
            current_holdings=current_holdings,
            target_weights=target_weights,
            max_deviation=max_deviation,
            deviated_assets=deviated_assets,
            timestamp=datetime.now()
        )
        
        return alert
    
    def format_alert_message(self, alert: DeviationAlert) -> str:
        """Format alert as Telegram message
        
        Args:
            alert: DeviationAlert object
            
        Returns:
            Formatted message string
        """
        total_value = sum(alert.current_holdings.values())
        
        message = "⚠️ 仓位偏离预警!\n\n"
        message += "由于市场波动，您的投资组合已偏离目标配置。\n\n"
        
        message += "偏离资产：\n"
        for asset in alert.deviated_assets:
            direction_emoji = "📈" if asset['direction'] == 'overweight' else "📉"
            # Escape special characters in symbol for Telegram markdown
            symbol = self._escape_markdown(asset['symbol'])
            message += (
                f"{direction_emoji} {symbol}: "
                f"{asset['current_weight']:.1%} (目标: {asset['target_weight']:.1%})\n"
                f"   偏离: {asset['deviation']:.1%} | "
                f"价值: ${asset['current_value']:,.2f}\n"
            )
        
        message += f"\n最大偏离度: {alert.max_deviation:.1%}\n"
        message += f"总资产: ${total_value:,.2f}\n\n"
        
        message += "💡 建议操作:\n"
        message += "• 考虑进行再平衡以回到目标配置\n"
        message += "• 使用 /optimize_wallet 命令重新分析\n"
        message += "• 或联系交易员获取专业建议\n\n"
        
        message += "此预警基于您上次优化的目标配置"
        
        return message
    
    def _escape_markdown(self, text: str) -> str:
        """Escape special characters for Telegram Markdown v2
        
        Args:
            text: Text to escape
            
        Returns:
            Escaped text
        """
        special_chars = r'\_*[]()~`>#+-=|{}.!'
        escaped = ''.join(f'\\{c}' if c in special_chars else c for c in text)
        return escaped
    
    def should_send_alert(
        self,
        user_id: int,
        wallet_address: str
    ) -> bool:
        """Check if we should send an alert (rate limiting)
        
        Args:
            user_id: User ID
            wallet_address: Wallet address
            
        Returns:
            True if alert should be sent, False otherwise
        """
        if not self.db_store:
            return True  # No DB, always send
        
        try:
            # Check last alert time
            last_alert = self.db_store.get_last_alert_time(user_id, wallet_address)
            
            if last_alert:
                # Don't send if less than check_interval_hours since last alert
                time_since_last = datetime.now() - last_alert
                if time_since_last < timedelta(hours=self.check_interval_hours):
                    logger.info(
                        f"Skipping alert for user {user_id}: "
                        f"Last alert was {time_since_last} ago"
                    )
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking alert timing: {e}")
            return True  # On error, allow alert
    
    def record_alert_sent(
        self,
        user_id: int,
        wallet_address: str
    ):
        """Record that an alert was sent
        
        Args:
            user_id: User ID
            wallet_address: Wallet address
        """
        if not self.db_store:
            return
        
        try:
            self.db_store.record_alert_sent(user_id, wallet_address, datetime.now())
        except Exception as e:
            logger.error(f"Error recording alert: {e}")
