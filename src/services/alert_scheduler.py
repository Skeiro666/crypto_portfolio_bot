"""
定时提醒系统 - 支持价格提醒、再平衡提醒等
"""

import json
import os
import asyncio
import logging
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


class AlertType(Enum):
    """提醒类型"""
    PRICE_ABOVE = "price_above"  # 价格高于阈值
    PRICE_BELOW = "price_below"  # 价格低于阈值
    REBALANCE = "rebalance"  # 再平衡提醒
    MARKET_STATE = "market_state"  # 市场状态变化
    VOLATILITY = "volatility"  # 波动率提醒


@dataclass
class Alert:
    """提醒配置"""
    id: str
    user_id: int
    alert_type: str
    symbol: str
    threshold: float
    created_at: str
    expires_at: Optional[str] = None
    is_active: bool = True
    triggered_at: Optional[str] = None
    trigger_count: int = 0
    max_triggers: int = 1
    notes: Optional[str] = None
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Alert':
        """从字典创建"""
        return cls(**data)
    
    def is_expired(self) -> bool:
        """检查是否已过期"""
        if self.expires_at:
            return datetime.now() > datetime.fromisoformat(self.expires_at)
        return False
    
    def can_trigger(self) -> bool:
        """检查是否可以触发"""
        if not self.is_active:
            return False
        if self.is_expired():
            return False
        if self.trigger_count >= self.max_triggers:
            return False
        return True


class AlertStore:
    """提醒存储"""
    
    def __init__(self, storage_dir: str = "data/alerts"):
        self.storage_dir = storage_dir
        os.makedirs(storage_dir, exist_ok=True)
    
    def _get_file_path(self) -> str:
        return os.path.join(self.storage_dir, "alerts.json")
    
    def _load_all(self) -> List[dict]:
        file_path = self._get_file_path()
        if not os.path.exists(file_path):
            return []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load alerts: {e}")
            return []
    
    def _save_all(self, alerts: List[dict]):
        file_path = self._get_file_path()
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(alerts, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Failed to save alerts: {e}")
            raise
    
    def create_alert(self, alert: Alert) -> Alert:
        """创建提醒"""
        alerts = self._load_all()
        alerts.append(alert.to_dict())
        self._save_all(alerts)
        logger.info(f"Created alert {alert.id} for user {alert.user_id}")
        return alert
    
    def get_user_alerts(self, user_id: int) -> List[Alert]:
        """获取用户的所有提醒"""
        alerts = self._load_all()
        return [
            Alert.from_dict(a) for a in alerts
            if a['user_id'] == user_id
        ]
    
    def get_active_alerts(self) -> List[Alert]:
        """获取所有活跃的提醒"""
        alerts = self._load_all()
        result = []
        for a in alerts:
            alert = Alert.from_dict(a)
            if alert.can_trigger():
                result.append(alert)
        return result
    
    def update_alert(self, alert: Alert):
        """更新提醒"""
        alerts = self._load_all()
        for i, a in enumerate(alerts):
            if a['id'] == alert.id:
                alerts[i] = alert.to_dict()
                break
        self._save_all(alerts)
    
    def delete_alert(self, alert_id: str) -> bool:
        """删除提醒"""
        alerts = self._load_all()
        original_len = len(alerts)
        alerts = [a for a in alerts if a['id'] != alert_id]
        if len(alerts) < original_len:
            self._save_all(alerts)
            return True
        return False
    
    def delete_user_alerts(self, user_id: int):
        """删除用户的所有提醒"""
        alerts = self._load_all()
        alerts = [a for a in alerts if a['user_id'] != user_id]
        self._save_all(alerts)


class AlertScheduler:
    """提醒调度器"""
    
    def __init__(
        self,
        check_interval: int = 60,
        price_fetcher=None
    ):
        """初始化提醒调度器
        
        Args:
            check_interval: 检查间隔（秒）
            price_fetcher: 价格获取函数
        """
        self.check_interval = check_interval
        self.price_fetcher = price_fetcher
        self.store = AlertStore()
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._callbacks: List[Callable] = []
    
    def add_callback(self, callback: Callable):
        """添加触发回调函数
        
        Args:
            callback: 回调函数，接收 (alert, current_price) 参数
        """
        self._callbacks.append(callback)
    
    async def start(self):
        """启动调度器"""
        if self._running:
            return
        
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("Alert scheduler started")
    
    async def stop(self):
        """停止调度器"""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Alert scheduler stopped")
    
    async def _run_loop(self):
        """运行检查循环"""
        while self._running:
            try:
                await self._check_alerts()
            except Exception as e:
                logger.error(f"Error checking alerts: {e}", exc_info=True)
            
            await asyncio.sleep(self.check_interval)
    
    async def _check_alerts(self):
        """检查所有活跃的提醒"""
        alerts = self.store.get_active_alerts()
        
        for alert in alerts:
            try:
                await self._check_single_alert(alert)
            except Exception as e:
                logger.error(f"Error checking alert {alert.id}: {e}")
    
    async def _check_single_alert(self, alert: Alert):
        """检查单个提醒"""
        if not self.price_fetcher:
            return
        
        try:
            # 获取当前价格
            current_price = await self.price_fetcher(alert.symbol)
            if current_price is None:
                return
            
            triggered = False
            
            if alert.alert_type == AlertType.PRICE_ABOVE.value:
                if current_price >= alert.threshold:
                    triggered = True
            elif alert.alert_type == AlertType.PRICE_BELOW.value:
                if current_price <= alert.threshold:
                    triggered = True
            
            if triggered:
                alert.trigger_count += 1
                alert.triggered_at = datetime.now().isoformat()
                
                if alert.trigger_count >= alert.max_triggers:
                    alert.is_active = False
                
                self.store.update_alert(alert)
                
                # 调用回调函数
                for callback in self._callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback(alert, current_price)
                        else:
                            callback(alert, current_price)
                    except Exception as e:
                        logger.error(f"Alert callback error: {e}")
        
        except Exception as e:
            logger.error(f"Error processing alert {alert.id}: {e}")
    
    def create_price_alert(
        self,
        user_id: int,
        symbol: str,
        alert_type: AlertType,
        threshold: float,
        expires_in_hours: Optional[int] = None,
        max_triggers: int = 1,
        notes: Optional[str] = None
    ) -> Alert:
        """创建价格提醒
        
        Args:
            user_id: 用户 ID
            symbol: 加密货币符号
            alert_type: 提醒类型
            threshold: 价格阈值
            expires_in_hours: 过期时间（小时）
            max_triggers: 最大触发次数
            notes: 备注
            
        Returns:
            创建的提醒
        """
        import uuid
        
        now = datetime.now()
        expires_at = None
        if expires_in_hours:
            expires_at = (now + timedelta(hours=expires_in_hours)).isoformat()
        
        alert = Alert(
            id=str(uuid.uuid4())[:8],
            user_id=user_id,
            alert_type=alert_type.value,
            symbol=symbol.upper(),
            threshold=threshold,
            created_at=now.isoformat(),
            expires_at=expires_at,
            max_triggers=max_triggers,
            notes=notes
        )
        
        return self.store.create_alert(alert)


# 全局调度器实例
_scheduler: Optional[AlertScheduler] = None


def get_alert_scheduler(price_fetcher=None) -> AlertScheduler:
    """获取全局提醒调度器"""
    global _scheduler
    if _scheduler is None:
        _scheduler = AlertScheduler(price_fetcher=price_fetcher)
    return _scheduler
