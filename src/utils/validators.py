"""
输入验证层 - 提供统一的输入验证功能
"""

import re
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """验证错误异常"""
    pass


class InputValidator:
    """输入验证器"""
    
    # EVM 地址正则表达式
    EVM_ADDRESS_PATTERN = re.compile(r'^0x[a-fA-F0-9]{40}$')
    
    # Solana 地址正则表达式（Base58 编码，32-44 字符）
    SOLANA_ADDRESS_PATTERN = re.compile(r'^[1-9A-HJ-NP-Za-km-z]{32,44}$')
    
    # TON 地址正则表达式（Base64 编码，以 UQ/EQ 开头，51 字符）
    TON_ADDRESS_PATTERN = re.compile(r'^[UE]Q[A-Za-z0-9_-]{49}$')
    
    # 支持的链列表
    SUPPORTED_CHAINS = {
        'ethereum': 'evm',
        'eth': 'evm',
        'bsc': 'evm',
        'polygon': 'evm',
        'matic': 'evm',
        'arbitrum': 'evm',
        'arb': 'evm',
        'optimism': 'evm',
        'op': 'evm',
        'base': 'evm',
        'avalanche': 'evm',
        'avax': 'evm',
        'fantom': 'evm',
        'ftm': 'evm',
        'solana': 'solana',
        'sol': 'solana',
        'ton': 'ton',
        'theopennetwork': 'ton',
    }
    
    # 加密货币符号正则表达式
    CRYPTO_SYMBOL_PATTERN = re.compile(r'^[A-Z0-9]{2,10}$')
    
    @classmethod
    def validate_wallet_address(cls, address: str, chain: str = 'ethereum') -> Tuple[bool, str]:
        """验证钱包地址格式
        
        Args:
            address: 钱包地址
            chain: 区块链类型
            
        Returns:
            (是否有效, 错误信息)
        """
        if not address or not isinstance(address, str):
            return False, "钱包地址不能为空"
        
        address = address.strip()
        
        if len(address) < 10:
            return False, "钱包地址长度不足"
        
        chain_type = cls.SUPPORTED_CHAINS.get(chain.lower(), 'evm')
        
        if chain_type == 'evm':
            if not cls.EVM_ADDRESS_PATTERN.match(address):
                return False, "无效的 EVM 地址格式（应为 0x 开头的 42 位十六进制字符串）"
        elif chain_type == 'solana':
            if not cls.SOLANA_ADDRESS_PATTERN.match(address):
                return False, "无效的 Solana 地址格式"
        elif chain_type == 'ton':
            if not cls.TON_ADDRESS_PATTERN.match(address):
                return False, "无效的 TON 地址格式（应为 UQ 或 EQ 开头的 51 位字符串）"
        
        return True, ""
    
    @classmethod
    def validate_crypto_symbols(cls, symbols: list) -> Tuple[bool, str]:
        """验证加密货币符号列表
        
        Args:
            symbols: 符号列表
            
        Returns:
            (是否有效, 错误信息)
        """
        if not symbols:
            return False, "至少需要一个加密货币符号"
        
        if len(symbols) < 2:
            return False, "至少需要两个不同的加密货币进行组合优化"
        
        if len(symbols) > 20:
            return False, "一次最多支持 20 个加密货币"
        
        seen = set()
        for symbol in symbols:
            if not isinstance(symbol, str):
                return False, f"无效的符号类型: {symbol}"
            
            symbol = symbol.strip().upper()
            
            if not symbol:
                return False, "符号不能为空"
            
            if not cls.CRYPTO_SYMBOL_PATTERN.match(symbol):
                return False, f"无效的符号格式: {symbol}（应为 2-10 位大写字母或数字）"
            
            if symbol in seen:
                return False, f"重复的符号: {symbol}"
            
            seen.add(symbol)
        
        return True, ""
    
    @classmethod
    def validate_chain(cls, chain: str) -> Tuple[bool, str]:
        """验证链名称
        
        Args:
            chain: 链名称
            
        Returns:
            (是否有效, 错误信息)
        """
        if not chain:
            return False, "链名称不能为空"
        
        chain = chain.lower().strip()
        
        if chain not in cls.SUPPORTED_CHAINS:
            supported = ', '.join(sorted(set(cls.SUPPORTED_CHAINS.keys())))
            return False, f"不支持的链: {chain}。支持的链: {supported}"
        
        return True, ""
    
    @classmethod
    def sanitize_address(cls, address: str) -> str:
        """清理地址（去除空格并转换为小写）
        
        Args:
            address: 原始地址
            
        Returns:
            清理后的地址
        """
        return address.strip().lower()
    
    @classmethod
    def mask_address(cls, address: str, visible_chars: int = 6) -> str:
        """脱敏处理地址（用于日志显示）
        
        Args:
            address: 完整地址
            visible_chars: 前后显示的字符数
            
        Returns:
            脱敏后的地址（如：0x1234...5678 或 UQ12...3456）
        """
        if not address or len(address) <= visible_chars * 2 + 4:
            return address
        
        # 检查是否有 0x 前缀
        if address.startswith('0x'):
            prefix = address[:visible_chars + 2]  # 包含 0x
        else:
            prefix = address[:visible_chars]
        
        suffix = address[-visible_chars:]
        return f"{prefix}...{suffix}"
    
    @classmethod
    def validate_amount(cls, amount: str) -> Tuple[bool, str, float]:
        """验证金额输入
        
        Args:
            amount: 金额字符串
            
        Returns:
            (是否有效, 错误信息, 解析后的金额)
        """
        try:
            value = float(amount)
            if value <= 0:
                return False, "金额必须大于 0", 0.0
            if value > 1e12:
                return False, "金额过大", 0.0
            return True, "", value
        except ValueError:
            return False, f"无效的数字格式: {amount}", 0.0
