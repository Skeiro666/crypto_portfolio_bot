"""
日志脱敏过滤器 - 隐藏敏感信息
"""

import logging
import re


class SensitiveDataFilter(logging.Filter):
    """日志过滤器：脱敏敏感数据"""
    
    # EVM 地址模式
    EVM_PATTERN = re.compile(r'0x[a-fA-F0-9]{40}')
    
    # Solana 地址模式
    SOLANA_PATTERN = re.compile(r'[1-9A-HJ-NP-Za-km-z]{32,44}')
    
    # API 密钥模式
    API_KEY_PATTERN = re.compile(r'(api[_-]?key|apikey)["\']?\s*[:=]\s*["\']?([a-zA-Z0-9_-]{20,})', re.IGNORECASE)
    
    # Telegram Bot Token 模式
    BOT_TOKEN_PATTERN = re.compile(r'\d{8,10}:[a-zA-Z0-9_-]{35}')
    
    def __init__(self, name: str = ""):
        super().__init__(name)
    
    def _mask_evm_address(self, text: str) -> str:
        """脱敏 EVM 地址"""
        def replacer(match):
            addr = match.group()
            return f"{addr[:6]}...{addr[-4:]}"
        return self.EVM_PATTERN.sub(replacer, text)
    
    def _mask_solana_address(self, text: str) -> str:
        """脱敏 Solana 地址"""
        def replacer(match):
            addr = match.group()
            return f"{addr[:4]}...{addr[-4:]}"
        return self.SOLANA_PATTERN.sub(replacer, text)
    
    def _mask_api_keys(self, text: str) -> str:
        """脱敏 API 密钥"""
        def replacer(match):
            key_type = match.group(1)
            return f"{key_type}=***MASKED***"
        return self.API_KEY_PATTERN.sub(replacer, text)
    
    def _mask_bot_tokens(self, text: str) -> str:
        """脱敏 Bot Token"""
        def replacer(match):
            token = match.group()
            parts = token.split(':')
            if len(parts) == 2:
                return f"{parts[0][:4]}...:{parts[1][:4]}..."
            return "***BOT_TOKEN_MASKED***"
        return self.BOT_TOKEN_PATTERN.sub(replacer, text)
    
    def filter(self, record: logging.LogRecord) -> bool:
        """过滤日志记录"""
        if isinstance(record.msg, str):
            record.msg = self._sanitize(record.msg)
        
        # 处理 args 中的敏感数据
        if record.args:
            sanitized_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    sanitized_args.append(self._sanitize(arg))
                else:
                    sanitized_args.append(arg)
            record.args = tuple(sanitized_args)
        
        return True
    
    def _sanitize(self, text: str) -> str:
        """脱敏处理文本"""
        if not isinstance(text, str):
            return text
        
        text = self._mask_evm_address(text)
        text = self._mask_solana_address(text)
        text = self._mask_api_keys(text)
        text = self._mask_bot_tokens(text)
        return text


def setup_log_sanitization(logger_name: str = None):
    """设置日志脱敏
    
    Args:
        logger_name: 日志器名称，如果为 None 则应用于根日志器
    """
    filter_obj = SensitiveDataFilter()
    
    if logger_name:
        logger = logging.getLogger(logger_name)
        logger.addFilter(filter_obj)
    else:
        # 应用于根日志器
        root_logger = logging.getLogger()
        root_logger.addFilter(filter_obj)
        
        # 也应用于所有已创建的日志器
        for logger_name in logging.root.manager.loggerDict:
            logger = logging.getLogger(logger_name)
            logger.addFilter(filter_obj)
