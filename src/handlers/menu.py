"""
Menu handler - Menu building and main menu logic
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import List, Tuple


def build_main_menu(translator, user_id: int, user_lang: str = 'en') -> InlineKeyboardMarkup:
    """Build the main menu keyboard
    
    Args:
        translator: TranslationManager instance
        user_id: User ID for language preference
        
    Returns:
        InlineKeyboardMarkup for the main menu
    """
    keyboard = [
        # Layer 1: Portfolio Diagnostic
        [InlineKeyboardButton(
            translator.t('button_portfolio', user_id=user_id),
            callback_data='portfolio'
        )],
        # Layer 2: Dynamic Rebalancing
        [
            InlineKeyboardButton(
                translator.t('button_wallet', user_id=user_id),
                callback_data='wallet'
            ),
            InlineKeyboardButton(
                translator.t('button_rebalance', user_id=user_id),
                callback_data='rebalance'
            ),
        ],
        # Layer 3: Market State
        [
            InlineKeyboardButton(
                translator.t('button_market', user_id=user_id),
                callback_data='market'
            ),
            InlineKeyboardButton(
                translator.t('button_optimize', user_id=user_id),
                callback_data='optimize'
            ),
        ],
        # Layer 4: Opportunity Alerts
        [InlineKeyboardButton(
            translator.t('button_alerts', user_id=user_id),
            callback_data='alerts'
        )],
        # Utilities
        [
            InlineKeyboardButton(
                translator.t('button_prices', user_id=user_id),
                callback_data='prices'
            ),
            InlineKeyboardButton(
                translator.t('button_coins', user_id=user_id),
                callback_data='coins'
            ),
        ],
        # Settings
        [
            InlineKeyboardButton(
                translator.t('button_language', user_id=user_id),
                callback_data='lang'
            ),
            InlineKeyboardButton(
                translator.t('button_help', user_id=user_id),
                callback_data='help'
            ),
        ],
    ]
    
    return InlineKeyboardMarkup(keyboard)


def build_back_menu(translator, user_id: int) -> InlineKeyboardMarkup:
    """Build the back menu keyboard
    
    Args:
        translator: TranslationManager instance
        user_id: User ID for language preference
        
    Returns:
        InlineKeyboardMarkup with back button
    """
    keyboard = [
        [InlineKeyboardButton(
            translator.t('button_back', user_id=user_id),
            callback_data='back'
        )]
    ]
    return InlineKeyboardMarkup(keyboard)


def build_inline_menu(
    translator,
    user_id: int,
    show_frontier: bool = True,
    show_risk: bool = True,
    show_correlation: bool = True
) -> List[Tuple[str, str]]:
    """Build inline menu buttons
    
    Args:
        translator: TranslationManager instance
        user_id: User ID for language preference
        show_frontier: Whether to show efficient frontier button
        show_risk: Whether to show risk analysis button
        show_correlation: Whether to show correlation button
        
    Returns:
        List of (label, callback_data) tuples
    """
    buttons = []
    
    if show_frontier:
        buttons.append((
            translator.t('button_view_frontier', user_id=user_id),
            'view_frontier'
        ))
    
    buttons.append((
        translator.t('button_view_allocations', user_id=user_id),
        'view_allocations'
    ))
    
    if show_risk:
        buttons.append((
            translator.t('button_risk_analysis', user_id=user_id),
            'risk_analysis'
        ))
    
    if show_correlation:
        buttons.append((
            translator.t('button_correlation', user_id=user_id),
            'correlation'
        ))
    
    return buttons
