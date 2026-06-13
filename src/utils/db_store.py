"""
Database storage for user preferences
Uses MySQL to persist user language preferences and other settings
Supports multiple concurrent users
"""

import mysql.connector
from mysql.connector import Error
from typing import Optional, Dict
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class DatabaseStore:
    """MySQL database storage for user preferences"""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 3306,
        user: str = "root",
        password: str = "",
        database: str = "crypto_bot"
    ):
        """
        Initialize database connection

        Args:
            host: MySQL host
            port: MySQL port
            user: MySQL username
            password: MySQL password
            database: Database name
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.connection = None
        self._connect()
        self._create_tables()

    def _connect(self):
        """Establish database connection"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database
            )
            if self.connection.is_connected():
                logger.info(f"Connected to MySQL database: {self.database}")
        except Error as e:
            logger.error(f"Error connecting to MySQL: {e}")
            raise

    def _ensure_connection(self):
        """Ensure database connection is active"""
        if not self.connection or not self.connection.is_connected():
            self._connect()

    def _create_tables(self):
        """Create necessary tables if they don't exist"""
        self._ensure_connection()
        
        cursor = self.connection.cursor()
        
        # Create user_preferences table
        create_table_query = """
        CREATE TABLE IF NOT EXISTS user_preferences (
            user_id BIGINT PRIMARY KEY,
            language VARCHAR(10) NOT NULL DEFAULT 'zh',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_language (language)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """
        
        cursor.execute(create_table_query)
        
        # Create rebalancing_alerts table for P1 feature
        create_alerts_table = """
        CREATE TABLE IF NOT EXISTS rebalancing_alerts (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id BIGINT NOT NULL,
            wallet_address VARCHAR(255) NOT NULL,
            last_alert_time TIMESTAMP NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            UNIQUE KEY unique_user_wallet (user_id, wallet_address),
            INDEX idx_user_id (user_id),
            INDEX idx_last_alert (last_alert_time)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """
        
        cursor.execute(create_alerts_table)
        self.connection.commit()
        cursor.close()
        logger.info("Database tables created/verified")

    def get_language(self, user_id: int, default: str = 'zh') -> str:
        """
        Get user's preferred language from database

        Args:
            user_id: Telegram user ID
            default: Default language if not found (default: 'zh' for Chinese)

        Returns:
            Language code ('en' or 'zh')
        """
        self._ensure_connection()
        
        try:
            cursor = self.connection.cursor()
            query = "SELECT language FROM user_preferences WHERE user_id = %s"
            cursor.execute(query, (user_id,))
            result = cursor.fetchone()
            cursor.close()
            
            if result:
                return result[0]
            else:
                # Insert default preference for new user
                self.set_language(user_id, default)
                return default
                
        except Error as e:
            logger.error(f"Error getting language for user {user_id}: {e}")
            return default

    def set_language(self, user_id: int, language: str):
        """
        Set user's preferred language in database

        Args:
            user_id: Telegram user ID
            language: Language code ('en' or 'zh')
        """
        if language not in ['en', 'zh']:
            raise ValueError(f"Invalid language: {language}. Must be 'en' or 'zh'")
        
        self._ensure_connection()
        
        try:
            cursor = self.connection.cursor()
            query = """
            INSERT INTO user_preferences (user_id, language) 
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE language = %s, updated_at = CURRENT_TIMESTAMP
            """
            cursor.execute(query, (user_id, language, language))
            self.connection.commit()
            cursor.close()
            logger.debug(f"Set language '{language}' for user {user_id}")
            
        except Error as e:
            logger.error(f"Error setting language for user {user_id}: {e}")
            raise

    def delete_user(self, user_id: int):
        """
        Delete user's preferences from database

        Args:
            user_id: Telegram user ID
        """
        self._ensure_connection()
        
        try:
            cursor = self.connection.cursor()
            query = "DELETE FROM user_preferences WHERE user_id = %s"
            cursor.execute(query, (user_id,))
            self.connection.commit()
            cursor.close()
            logger.info(f"Deleted preferences for user {user_id}")
            
        except Error as e:
            logger.error(f"Error deleting user {user_id}: {e}")
            raise

    def get_all_users(self) -> Dict[int, str]:
        """
        Get all users and their language preferences

        Returns:
            Dictionary mapping user_id to language
        """
        self._ensure_connection()
        
        try:
            cursor = self.connection.cursor()
            query = "SELECT user_id, language FROM user_preferences"
            cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            
            return {row[0]: row[1] for row in results}
            
        except Error as e:
            logger.error(f"Error getting all users: {e}")
            return {}

    def get_last_alert_time(self, user_id: int, wallet_address: str):
            """
            Get last alert time for a user and wallet
                
            Args:
                user_id: Telegram user ID
                wallet_address: Wallet address
                    
            Returns:
                datetime of last alert or None
            """
            self._ensure_connection()
                
            try:
                cursor = self.connection.cursor()
                query = "SELECT last_alert_time FROM rebalancing_alerts WHERE user_id = %s AND wallet_address = %s"
                cursor.execute(query, (user_id, wallet_address))
                result = cursor.fetchone()
                cursor.close()
                    
                if result and result[0]:
                    return result[0]
                return None
                    
            except Error as e:
                logger.error(f"Error getting last alert time: {e}")
                return None

    def record_alert_sent(self, user_id: int, wallet_address: str, alert_time):
            """
            Record that an alert was sent
                
            Args:
                user_id: Telegram user ID
                wallet_address: Wallet address
                alert_time: When the alert was sent
            """
            self._ensure_connection()
                
            try:
                cursor = self.connection.cursor()
                # Use INSERT ... ON DUPLICATE KEY UPDATE for upsert
                query = """
                INSERT INTO rebalancing_alerts (user_id, wallet_address, last_alert_time)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE last_alert_time = %s
                """
                cursor.execute(query, (user_id, wallet_address, alert_time, alert_time))
                self.connection.commit()
                cursor.close()
                logger.info(f"Alert recorded for user {user_id}, wallet {wallet_address[:8]}...")
                    
            except Error as e:
                logger.error(f"Error recording alert: {e}")
                self.connection.rollback()

    def get_user_count(self) -> int:
        """Get total number of users in database"""
        self._ensure_connection()
        
        try:
            cursor = self.connection.cursor()
            query = "SELECT COUNT(*) FROM user_preferences"
            cursor.execute(query)
            result = cursor.fetchone()
            cursor.close()
            
            return result[0] if result else 0
            
        except Error as e:
            logger.error(f"Error getting user count: {e}")
            return 0

    def close(self):
        """Close database connection"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            logger.info("Database connection closed")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()


def create_database_if_not_exists(
    host: str = "localhost",
    port: int = 3306,
    user: str = "root",
    password: str = "",
    database: str = "crypto_bot"
):
    """
    Create database if it doesn't exist

    Args:
        host: MySQL host
        port: MySQL port
        user: MySQL username
        password: MySQL password
        database: Database name to create
    """
    try:
        # Connect without specifying database
        connection = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            connection.commit()
            cursor.close()
            connection.close()
            logger.info(f"Database '{database}' created or verified")
            
    except Error as e:
        logger.error(f"Error creating database: {e}")
        raise
