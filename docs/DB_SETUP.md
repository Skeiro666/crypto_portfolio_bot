# MySQL Database Setup Guide

This guide explains how to set up MySQL database for the Crypto Portfolio Optimizer Bot.

## Prerequisites

- MySQL Server 5.7 or higher (or MariaDB 10.2+)
- Python 3.8+
- `mysql-connector-python` package (already in requirements.txt)

## Step 1: Install MySQL

### Windows
1. Download MySQL Installer from https://dev.mysql.com/downloads/installer/
2. Run installer and choose "Developer Default" or "Server only"
3. Set root password during installation
4. Keep default port (3306)

### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install mysql-server
sudo mysql_secure_installation
```

### macOS
```bash
brew install mysql
brew services start mysql
```

## Step 2: Create Database

Connect to MySQL as root:

```bash
mysql -u root -p
```

Create the database:

```sql
CREATE DATABASE IF NOT EXISTS crypto_bot CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Create a dedicated user (recommended for security):

```sql
CREATE USER 'cryptobot'@'localhost' IDENTIFIED BY 'your_secure_password';
GRANT ALL PRIVILEGES ON crypto_bot.* TO 'cryptobot'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

## Step 3: Configure Bot

Edit `.env` file:

```bash
cp .env.example .env
nano .env  # or use notepad on Windows
```

Update database settings:

```env
# Enable database storage
USE_DATABASE=true

# Database connection
DB_HOST=localhost
DB_PORT=3306
DB_USER=cryptobot          # or 'root' if using root
DB_PASSWORD=your_secure_password
DB_NAME=crypto_bot

# Default language (Chinese)
DEFAULT_LANGUAGE=zh
```

## Step 4: Test Connection

Run the bot:

```bash
python main.py
```

You should see:
```
✓ Using MySQL database for language preferences
Connected to MySQL database: crypto_bot
Database tables created/verified
```

## Database Schema

The bot automatically creates the following table:

```sql
CREATE TABLE user_preferences (
    user_id BIGINT PRIMARY KEY,
    language VARCHAR(10) NOT NULL DEFAULT 'zh',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_language (language)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

### Table Structure

| Column | Type | Description |
|--------|------|-------------|
| `user_id` | BIGINT | Telegram user ID (primary key) |
| `language` | VARCHAR(10) | Language code ('en' or 'zh') |
| `created_at` | TIMESTAMP | When preference was created |
| `updated_at` | TIMESTAMP | When preference was last updated |

## Fallback to File-Based Storage

If you don't want to use MySQL, the bot can fall back to file-based storage:

1. Set `USE_DATABASE=false` in `.env`
2. Or don't install `mysql-connector-python`

Language preferences will be saved to `data/language_prefs.json`

## Multi-User Support

The database design supports multiple concurrent users:

- Each user has their own row in `user_preferences`
- User IDs are unique (Telegram user ID)
- Default language is Chinese ('zh')
- Language can be changed anytime with `/lang` command

### Example Queries

Get all users:
```sql
SELECT user_id, language FROM user_preferences;
```

Count users by language:
```sql
SELECT language, COUNT(*) as count 
FROM user_preferences 
GROUP BY language;
```

Delete a user:
```sql
DELETE FROM user_preferences WHERE user_id = 123456789;
```

## Troubleshooting

### "Error connecting to MySQL"

1. Check MySQL is running: `systemctl status mysql` (Linux) or check Services (Windows)
2. Verify credentials in `.env`
3. Test connection manually: `mysql -u cryptobot -p crypto_bot`

### "Access denied for user"

1. Check username and password in `.env`
2. Verify user has permissions:
   ```sql
   SHOW GRANTS FOR 'cryptobot'@'localhost';
   ```

### "Table doesn't exist"

The bot creates tables automatically on startup. If this fails:
1. Check database user has CREATE permission
2. Manually create table (see schema above)

### Switching from File to Database

If you were using file-based storage and want to migrate to MySQL:

1. Start MySQL and configure `.env`
2. Run bot once to create tables
3. Manually migrate data from `data/language_prefs.json` to MySQL:
   ```sql
   INSERT INTO user_preferences (user_id, language) VALUES 
   (123456789, 'zh'),
   (987654321, 'en');
   ```

## Performance Considerations

For large deployments (>10,000 users):

1. Add indexes:
   ```sql
   CREATE INDEX idx_created ON user_preferences(created_at);
   ```

2. Use connection pooling (add to future versions)

3. Monitor query performance:
   ```sql
   EXPLAIN SELECT * FROM user_preferences WHERE user_id = 123456789;
   ```

## Backup and Restore

Backup database:
```bash
mysqldump -u root -p crypto_bot > crypto_bot_backup.sql
```

Restore database:
```bash
mysql -u root -p crypto_bot < crypto_bot_backup.sql
```

## Security Best Practices

1. ✅ Use dedicated database user (not root)
2. ✅ Use strong passwords
3. ✅ Limit user privileges to only what's needed
4. ✅ Enable SSL for remote connections
5. ✅ Regular backups
6. ✅ Monitor access logs

## Next Steps

- Set up automated backups
- Configure monitoring/alerts
- Consider read replicas for high availability
- Implement connection pooling for better performance
