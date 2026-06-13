"""
Application settings and configuration
Loads environment variables and provides configuration
"""

import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables
load_dotenv()


class Settings:
    """Application settings loaded from environment variables"""

    # Telegram Bot Configuration
    TELEGRAM_BOT_TOKEN: Optional[str] = os.getenv('TELEGRAM_BOT_TOKEN')

    # CoinGecko API Configuration
    COINGECKO_API_KEY: Optional[str] = os.getenv('COINGECKO_API_KEY')

    # Application Configuration
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    DEFAULT_LANGUAGE: str = os.getenv('DEFAULT_LANGUAGE', 'zh')  # Changed to Chinese as default

    # Data Configuration
    DEFAULT_HISTORY_DAYS: int = int(os.getenv('DEFAULT_HISTORY_DAYS', '365'))
    DEFAULT_CURRENCY: str = os.getenv('DEFAULT_CURRENCY', 'usd')

    # Database Configuration
    DB_HOST: str = os.getenv('DB_HOST', 'localhost')
    DB_PORT: int = int(os.getenv('DB_PORT', '3306'))
    DB_USER: str = os.getenv('DB_USER', 'root')
    DB_PASSWORD: str = os.getenv('DB_PASSWORD', '')
    DB_NAME: str = os.getenv('DB_NAME', 'crypto_bot')
    USE_DATABASE: bool = os.getenv('USE_DATABASE', 'true').lower() == 'true'

    @classmethod
    def validate(cls):
        """Validate required settings"""
        if not cls.TELEGRAM_BOT_TOKEN:
            raise ValueError(
                "TELEGRAM_BOT_TOKEN is required. "
                "Please set it in .env file or environment variables."
            )

    @classmethod
    def get_bot_token(cls) -> str:
        """Get Telegram bot token"""
        cls.validate()
        return cls.TELEGRAM_BOT_TOKEN

    @classmethod
    def get_coingecko_api_key(cls) -> Optional[str]:
        """Get CoinGecko API key (optional)"""
        return cls.COINGECKO_API_KEY

    @classmethod
    def is_production(cls) -> bool:
        """Check if running in production mode"""
        return os.getenv('ENVIRONMENT', 'development').lower() == 'production'
