"""
进度追踪器 - 在长时间操作中向用户反馈进度
完成后自动删除进度消息
"""

import asyncio
import time
from typing import Optional
from telegram import Update, Message


class ProgressTracker:
    """
    进度追踪器
    
    提供普通简洁的进度条显示，完成后自动删除进度消息
    """
    
    def __init__(
        self,
        update_obj: Update,
        title: str = "正在处理...",
        auto_delete: bool = True
    ):
        """初始化进度追踪器
        
        Args:
            update_obj: Telegram Update 对象
            title: 进度标题
            auto_delete: 完成后是否自动删除进度消息
        """
        self.update_obj = update_obj  # 使用不同的名称，避免与方法名冲突
        self.title = title
        self.auto_delete = auto_delete
        self.message: Optional[Message] = None
        self._progress = 0
        self._start_time = 0
    
    async def start(self):
        """开始进度追踪"""
        self._start_time = time.time()
        self._progress = 0
        
        # 发送初始进度消息
        self.message = await self.update_obj.message.reply_text(
            self._build_message()
        )
    
    async def update(self, progress: int, message: str = None):
        """更新进度
        
        Args:
            progress: 当前进度 (0-100)
            message: 自定义消息
        """
        self._progress = max(0, min(100, progress))
        
        if self.message:
            try:
                await self.message.edit_text(
                    self._build_message(custom_msg=message)
                )
            except Exception:
                pass
    
    async def complete(self, success: bool = True, delete_message: bool = None):
        """完成进度追踪
        
        Args:
            success: 是否成功
            delete_message: 是否删除进度消息（默认使用初始化时的设置）
        """
        # 确定是否删除消息
        should_delete = delete_message if delete_message is not None else self.auto_delete
        
        if self.message:
            try:
                if should_delete:
                    # 删除进度消息
                    await self.message.delete()
                else:
                    # 显示完成消息
                    elapsed = time.time() - self._start_time
                    status = "✅" if success else "❌"
                    await self.message.edit_text(
                        f"{status} {self.title}\n\n"
                        f"⏱️ 耗时: {elapsed:.1f} 秒\n"
                        f"🏆 任务完成！"
                    )
            except Exception:
                pass
        
        self.message = None
    
    def _build_message(self, custom_msg: str = None) -> str:
        """构建进度消息"""
        # 获取当前进度
        percent = self._progress
        
        # 构建进度条
        progress_bar = self._build_progress_bar(percent)
        
        # 构建消息
        message = f"⏳ *{self.title}*\n\n"
        message += f"{progress_bar}\n"
        message += f"📈 进度: {percent}%"
        
        if custom_msg:
            message += f"\n\n💬 {custom_msg}"
        
        return message
    
    def _build_progress_bar(self, percent: int) -> str:
        """构建进度条"""
        total_blocks = 10
        filled_blocks = int(percent / 10)
        
        bar = ""
        for i in range(total_blocks):
            if i < filled_blocks:
                bar += "█"
            else:
                bar += "░"
        
        return bar


class ProgressContext:
    """
    上下文管理器版本的进度追踪器
    
    使用方式：
    async with ProgressContext(update, "正在分析市场...") as progress:
        # 执行长时间操作
        await progress.update(50, "正在获取数据...")
        # 完成后自动删除进度消息
    """
    
    def __init__(self, update: Update, title: str = "正在处理..."):
        self.tracker = ProgressTracker(update, title)
    
    async def __aenter__(self):
        await self.tracker.start()
        return self.tracker
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        success = exc_type is None
        await self.tracker.complete(success=success)


# 保持向后兼容的别名
CXKProgressContext = ProgressContext
