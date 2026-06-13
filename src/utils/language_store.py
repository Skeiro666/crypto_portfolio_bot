"""
Language preference storage
Persists user language preferences to file
"""

import json
import os
from typing import Dict, Optional
from pathlib import Path


class LanguageStore:
    """Stores and retrieves user language preferences from file"""

    def __init__(self, storage_file: str = "data/language_prefs.json"):
        """
        Initialize language store

        Args:
            storage_file: Path to the JSON file for storing preferences
        """
        self.storage_file = Path(storage_file)
        self.preferences: Dict[int, str] = {}
        self._load_preferences()

    def _ensure_directory(self):
        """Ensure the data directory exists"""
        self.storage_file.parent.mkdir(parents=True, exist_ok=True)

    def _load_preferences(self):
        """Load preferences from file"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    self.preferences = json.load(f)
                # Convert string keys back to int
                self.preferences = {int(k): v for k, v in self.preferences.items()}
            except (json.JSONDecodeError, ValueError) as e:
                print(f"Warning: Could not load language preferences: {e}")
                self.preferences = {}

    def _save_preferences(self):
        """Save preferences to file"""
        self._ensure_directory()
        try:
            # Convert int keys to strings for JSON
            json_prefs = {str(k): v for k, v in self.preferences.items()}
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(json_prefs, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Warning: Could not save language preferences: {e}")

    def get_language(self, user_id: int, default: str = 'en') -> str:
        """
        Get user's preferred language

        Args:
            user_id: Telegram user ID
            default: Default language if not set

        Returns:
            Language code ('en' or 'zh')
        """
        return self.preferences.get(user_id, default)

    def set_language(self, user_id: int, language: str):
        """
        Set user's preferred language

        Args:
            user_id: Telegram user ID
            language: Language code ('en' or 'zh')
        """
        if language in ['en', 'zh']:
            self.preferences[user_id] = language
            self._save_preferences()

    def delete_language(self, user_id: int):
        """
        Delete user's language preference

        Args:
            user_id: Telegram user ID
        """
        if user_id in self.preferences:
            del self.preferences[user_id]
            self._save_preferences()

    def get_all_preferences(self) -> Dict[int, str]:
        """Get all stored preferences"""
        return self.preferences.copy()
