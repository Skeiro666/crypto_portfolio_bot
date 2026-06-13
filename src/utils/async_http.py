"""
异步 HTTP 客户端 - 基于 aiohttp 的异步请求封装
替代 requests 库，避免阻塞事件循环
"""

import os
import sys
import aiohttp
import asyncio
import logging
from typing import Optional, Dict, Any

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.constants import APIConstants

logger = logging.getLogger(__name__)


class AsyncHTTPClient:
    """异步 HTTP 客户端"""
    
    def __init__(self, session: Optional[aiohttp.ClientSession] = None):
        """初始化异步 HTTP 客户端
        
        Args:
            session: 可选的现有 aiohttp 会话
        """
        self._session = session
        self._owned_session = session is None
    
    @property
    def session(self) -> aiohttp.ClientSession:
        """获取或创建 aiohttp 会话"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=APIConstants.REQUEST_TIMEOUT)
            )
        return self._session
    
    async def get(
        self,
        url: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """发送异步 GET 请求
        
        Args:
            url: 请求 URL
            params: URL 参数
            headers: 请求头
            timeout: 超时时间（秒）
            
        Returns:
            JSON 响应数据
            
        Raises:
            aiohttp.ClientError: 请求失败
        """
        client_timeout = aiohttp.ClientTimeout(
            total=timeout or APIConstants.REQUEST_TIMEOUT
        )
        
        async with self.session.get(
            url,
            params=params,
            headers=headers,
            timeout=client_timeout
        ) as response:
            response.raise_for_status()
            return await response.json()
    
    async def post(
        self,
        url: str,
        data: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """发送异步 POST 请求
        
        Args:
            url: 请求 URL
            data: 表单数据
            json_data: JSON 数据
            headers: 请求头
            timeout: 超时时间（秒）
            
        Returns:
            JSON 响应数据
        """
        client_timeout = aiohttp.ClientTimeout(
            total=timeout or APIConstants.REQUEST_TIMEOUT
        )
        
        async with self.session.post(
            url,
            data=data,
            json=json_data,
            headers=headers,
            timeout=client_timeout
        ) as response:
            response.raise_for_status()
            return await response.json()
    
    async def get_with_retry(
        self,
        url: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        max_retries: int = 3,
        base_delay: float = 1.0
    ) -> Dict[str, Any]:
        """发送异步 GET 请求（带重试机制）
        
        Args:
            url: 请求 URL
            params: URL 参数
            headers: 请求头
            max_retries: 最大重试次数
            base_delay: 基础延迟时间（秒）
            
        Returns:
            JSON 响应数据
            
        Raises:
            Exception: 所有重试都失败
        """
        last_error = None
        
        for attempt in range(max_retries):
            try:
                return await self.get(url, params=params, headers=headers)
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                last_error = e
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)  # 指数退避
                    logger.warning(
                        f"Request failed (attempt {attempt + 1}/{max_retries}), "
                        f"retrying in {delay}s: {e}"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"Request failed after {max_retries} attempts: {e}")
        
        raise Exception(f"Request failed after {max_retries} attempts: {last_error}")
    
    async def close(self):
        """关闭会话"""
        if self._session and not self._session.closed:
            await self._session.close()
            logger.debug("AsyncHTTPClient session closed")
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# 全局异步 HTTP 客户端实例
_async_client: Optional[AsyncHTTPClient] = None


async def get_async_client() -> AsyncHTTPClient:
    """获取全局异步 HTTP 客户端"""
    global _async_client
    if _async_client is None:
        _async_client = AsyncHTTPClient()
    return _async_client


async def close_async_client():
    """关闭全局异步 HTTP 客户端"""
    global _async_client
    if _async_client:
        await _async_client.close()
        _async_client = None
