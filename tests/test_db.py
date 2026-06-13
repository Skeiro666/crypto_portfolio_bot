"""
Test database connectivity and operations
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from config.settings import Settings


def test_database_connection():
    """Test MySQL database connection"""
    print("Testing MySQL Database Connection...")
    print("=" * 50)

    if not Settings.USE_DATABASE:
        print("⚠️  USE_DATABASE is set to false in .env")
        print("Set USE_DATABASE=true to test database connection")
        return False

    try:
        from utils.db_store import DatabaseStore, create_database_if_not_exists
        
        print(f"\nDatabase Configuration:")
        print(f"  Host: {Settings.DB_HOST}")
        print(f"  Port: {Settings.DB_PORT}")
        print(f"  User: {Settings.DB_USER}")
        print(f"  Database: {Settings.DB_NAME}")
        print(f"  Default Language: {Settings.DEFAULT_LANGUAGE}")
        
        # Create database if it doesn't exist
        print("\n1. Creating database if not exists...")
        create_database_if_not_exists(
            host=Settings.DB_HOST,
            port=Settings.DB_PORT,
            user=Settings.DB_USER,
            password=Settings.DB_PASSWORD,
            database=Settings.DB_NAME
        )
        print("   ✓ Database created/verified")
        
        # Connect to database
        print("\n2. Connecting to database...")
        db = DatabaseStore(
            host=Settings.DB_HOST,
            port=Settings.DB_PORT,
            user=Settings.DB_USER,
            password=Settings.DB_PASSWORD,
            database=Settings.DB_NAME
        )
        print("   ✓ Connected successfully")
        
        # Test get_language (should insert default)
        print("\n3. Testing get_language for new user...")
        test_user_id = 999999999
        lang = db.get_language(test_user_id, default='zh')
        print(f"   User {test_user_id} language: {lang}")
        assert lang == 'zh', f"Expected 'zh', got '{lang}'"
        print("   ✓ Default language (Chinese) working")
        
        # Test set_language
        print("\n4. Testing set_language...")
        db.set_language(test_user_id, 'en')
        lang = db.get_language(test_user_id)
        print(f"   User {test_user_id} language after update: {lang}")
        assert lang == 'en', f"Expected 'en', got '{lang}'"
        print("   ✓ Language update working")
        
        # Test get_all_users
        print("\n5. Testing get_all_users...")
        users = db.get_all_users()
        print(f"   Total users in database: {len(users)}")
        if test_user_id in users:
            print(f"   ✓ Test user found with language: {users[test_user_id]}")
        
        # Test user count
        print("\n6. Testing user count...")
        count = db.get_user_count()
        print(f"   User count: {count}")
        assert count >= 1, "Should have at least 1 user"
        print("   ✓ User count working")
        
        # Cleanup
        print("\n7. Cleaning up test data...")
        db.delete_user(test_user_id)
        print("   ✓ Test user deleted")
        
        # Close connection
        db.close()
        print("\n8. Connection closed")
        
        print("\n" + "=" * 50)
        print("[SUCCESS] All database tests passed! ✓")
        print("=" * 50)
        return True
        
    except ImportError as e:
        print(f"\n[ERROR] mysql-connector-python not installed: {e}")
        print("Install with: pip install mysql-connector-python")
        return False
        
    except Exception as e:
        print(f"\n[ERROR] Database test failed: {e}")
        print("\nTroubleshooting:")
        print("1. Check MySQL is running")
        print("2. Verify credentials in .env file")
        print("3. Test connection: mysql -u root -p")
        print("4. Check .env.example for configuration example")
        return False


if __name__ == '__main__':
    success = test_database_connection()
    sys.exit(0 if success else 1)
