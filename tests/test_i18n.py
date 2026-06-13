"""
Test i18n functionality
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from i18n.translations import TranslationManager


def test_i18n():
    """Test internationalization"""
    print("Testing i18n...")

    translator = TranslationManager(default_language='en')

    # Test English
    print("\n1. Testing English translations...")
    welcome_en = translator.get('welcome', 'en')
    print(f"   Welcome message length: {len(welcome_en)} chars")
    print(f"   Contains 'Crypto': {'Crypto' in welcome_en}")

    # Test Chinese
    print("\n2. Testing Chinese translations...")
    welcome_zh = translator.get('welcome', 'zh')
    print(f"   Welcome message length: {len(welcome_zh)} chars")
    print(f"   Contains Chinese chars: {any('\u4e00' <= c <= '\u9fff' for c in welcome_zh)}")

    # Test user language preference
    print("\n3. Testing user language preference...")
    translator.set_user_language(12345, 'zh')
    lang = translator.get_user_language(12345)
    print(f"   User 12345 language: {lang}")

    # Test metric translations
    print("\n4. Testing metric translations...")
    metrics = ['metric_return', 'metric_volatility', 'metric_sharpe_ratio']
    for metric in metrics:
        en_text = translator.get(metric, 'en')
        zh_text = translator.get(metric, 'zh')
        print(f"   {metric}: EN='{en_text}', ZH='{zh_text}'")

    print("\n[SUCCESS] i18n tests completed!")


if __name__ == '__main__':
    test_i18n()
