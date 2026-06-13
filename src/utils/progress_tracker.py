"""
进度追踪器 - 在长时间操作中向用户反馈进度
"""

import asyncio
import time
from typing import Optional, Callable, Awaitable
from telegram import Update, Message


class ProgressTracker:
    """进度追踪器，用于在长时间操作中更新用户界面"""
    
    def __init__(
        self,
        update: Update,
        initial_message: str,
        update_interval: float = 3.0
    ):
        """初始化进度追踪器
        
        Args:
            update: Telegram Update 对象
            initial_message: 初始消息文本
            update_interval: 更新间隔（秒）
        """
        self.update = update
        self.message: Optional[Message] = None
        self.initial_message = initial_message
        self.update_interval = update_interval
        self.start_time = time.time()
        self.stages = []
        self.current_stage = 0
        self._update_task: Optional[asyncio.Task] = None
    
    async def start(self):
        """开始进度追踪"""
        self.message = await self.update.message.reply_text(
            f"⏳ {self.initial_message}\n\n"
            f"🔄 准备中..."
        )
        self._update_task = asyncio.create_task(self._auto_update())
    
    def set_stages(self, stages: list):
        """设置操作阶段列表
        
        Args:
            stages: 阶段名称列表
        """
        self.stages = stages
        self.current_stage = 0
    
    async def advance_stage(self, stage_name: Optional[str] = None):
        """进入下一个阶段
        
        Args:
            stage_name: 阶段名称（如果为 None 则使用 stages 列表中的下一个）
        """
        if stage_name:
            self.stages.append(stage_name)
        
        if self.current_stage < len(self.stages):
            self.current_stage += 1
            await self._update_message()
    
    async def update_progress(self, custom_text: str):
        """更新进度消息
        
        Args:
            custom_text: 自定义进度文本
        """
        if self.message:
            try:
                await self.message.edit_text(custom_text)
            except Exception:
                pass
    
    async def complete(self, final_message: Optional[str] = None):
        """完成进度追踪
        
        Args:
            final_message: 最终消息文本
        """
        if self._update_task:
            self._update_task.cancel()
            try:
                await self._update_task
            except asyncio.CancelledError:
                pass
        
        elapsed = time.time() - self.start_time
        
        if self.message:
            try:
                if final_message:
                    await self.message.edit_text(final_message)
                else:
                    await self.message.edit_text(
                        f"✅ {self.initial_message}\n\n"
                        f"⏱️ 完成，耗时 {elapsed:.1f} 秒"
                    )
            except Exception:
                pass
    
    async def _auto_update(self):
        """自动更新进度消息"""
        try:
            while True:
                await asyncio.sleep(self.update_interval)
                await self._update_message()
        except asyncio.CancelledError:
            pass
    
    async def _update_message(self):
        """更新进度消息"""
        if not self.message:
            return
        
        elapsed = time.time() - self.start_time
        
        progress_text = f"⏳ {self.initial_message}\n\n"
        
        # 显示阶段进度
        if self.stages and self.current_stage > 0:
            progress_text += "📋 进度:\n"
            for i, stage in enumerate(self.stages):
                if i < self.current_stage - 1:
                    progress_text += f"  ✅ {stage}\n"
                elif i == self.current_stage - 1:
                    progress_text += f"  🔄 {stage} (进行中...)\n"
                else:
                    progress_text += f"  ⏳ {stage}\n"
            progress_text += "\n"
        
        progress_text += f"⏱️ 已耗时: {elapsed:.1f} 秒"
        
        try:
            await self.message.edit_text(progress_text)
        except Exception:
            pass


class WalletAnalysisProgress(ProgressTracker):
    """钱包分析专用进度追踪器"""
    
    def __init__(self, update: Update):
        super().__init__(
            update,
            "🔍 正在分析钱包持仓...",
            update_interval=2.0
        )
        self.set_stages([
            "验证地址格式",
            "获取链上数据",
            "查询代币价格",
            "计算持仓价值",
            "生成分析报告"
        ])


class OptimizationProgress(ProgressTracker):
    """组合优化专用进度追踪器"""
    
    def __init__(self, update: Update, window_count: int = 3):
        super().__init__(
            update,
            "📊 正在运行组合优化...",
            update_interval=3.0
        )
        stages = ["获取历史价格数据"]
        for i in range(window_count):
            stages.append(f"优化时间窗口 {i+1}/{window_count}")
        stages.extend([
            "计算最优配置",
            "生成分析报告"
        ])
        self.set_stages(stages)


class MarketAnalysisProgress(ProgressTracker):
    """市场分析专用进度追踪器"""
    
    def __init__(self, update: Update):
        super().__init__(
            update,
            "📈 正在分析市场状态...",
            update_interval=2.0
        )
        self.set_stages([
            "获取市场数据",
            "计算波动率指标",
            "检测市场趋势",
            "生成市场报告"
        ])
