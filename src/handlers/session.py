"""
Session management handler - User session handling
"""

import time
import logging
from typing import Dict, Optional
from config.constants import BotConstants

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages user sessions with expiration"""
    
    def __init__(self, session_expiry: int = BotConstants.SESSION_EXPIRY):
        """Initialize session manager
        
        Args:
            session_expiry: Session expiry time in seconds (default from BotConstants)
        """
        self._sessions: Dict[int, Dict] = {}
        self._session_expiry = session_expiry
    
    def store_session(self, user_id: int, data: dict):
        """Store session data for a user with timestamp
        
        Args:
            user_id: User ID
            data: Session data to store
        """
        if user_id not in self._sessions:
            self._sessions[user_id] = {}
        self._sessions[user_id].update(data)
        self._sessions[user_id]['timestamp'] = time.time()
        logger.debug(f"Stored session for user {user_id}")
    
    def get_session(self, user_id: int) -> Optional[dict]:
        """Get session data for a user, checking for expiration
        
        Args:
            user_id: User ID
            
        Returns:
            Session data or None if expired/not found
        """
        session = self._sessions.get(user_id)
        if session:
            if self._is_expired(session):
                self._remove_session(user_id)
                logger.debug(f"Session expired for user {user_id}")
                return None
        return session
    
    def _is_expired(self, session: dict) -> bool:
        """Check if session is expired
        
        Args:
            session: Session data
            
        Returns:
            True if expired, False otherwise
        """
        return time.time() - session.get('timestamp', 0) > self._session_expiry
    
    def _remove_session(self, user_id: int):
        """Remove session for a user
        
        Args:
            user_id: User ID
        """
        if user_id in self._sessions:
            del self._sessions[user_id]
    
    def cleanup_expired(self) -> int:
        """Clean up all expired sessions
        
        Returns:
            Number of sessions cleaned up
        """
        now = time.time()
        expired_users = [
            user_id for user_id, session in self._sessions.items()
            if now - session.get('timestamp', 0) > self._session_expiry
        ]
        for user_id in expired_users:
            del self._sessions[user_id]
        
        if expired_users:
            logger.info(f"Cleaned up {len(expired_users)} expired sessions")
        
        return len(expired_users)
    
    @property
    def session_count(self) -> int:
        """Get number of active sessions
        
        Returns:
            Number of active sessions
        """
        return len(self._sessions)
