# Quick Start Guide

Get your Crypto Portfolio Optimizer Bot running in 5 minutes!

## Prerequisites

- Python 3.8 or higher
- Telegram account

## Step 1: Install Dependencies

```bash
cd crypto_portfolio_bot
pip install -r requirements.txt
```

## Step 2: Create Telegram Bot

1. Open Telegram and search for `@BotFather`
2. Send `/newbot` command
3. Follow the instructions:
   - Choose a name for your bot (e.g., "Crypto Portfolio Optimizer")
   - Choose a username (must end in 'bot', e.g., "my_crypto_optimizer_bot")
4. Copy the token provided (looks like: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`)

## Step 3: Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env file and add your bot token
# On Windows: notepad .env
# On Mac/Linux: nano .env
```

Add your token:
```
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
```

Optional: Set default language to Chinese:
```
DEFAULT_LANGUAGE=zh
```

## Step 4: Run the Bot

```bash
python main.py
```

You should see:
```
Bot is running... Press Ctrl+C to stop
```

## Step 5: Test Your Bot

1. Open Telegram and search for your bot by username
2. Send `/start` to begin
3. Try these commands:
   - `/coins` - See supported cryptocurrencies
   - `/prices BTC ETH` - Check current prices
   - `/optimize BTC ETH SOL` - Optimize a portfolio

## Example Usage

### English
```
/optimize BTC ETH SOL ADA
```

The bot will:
1. Fetch 365 days of historical data
2. Calculate optimal portfolios
3. Show allocation recommendations
4. Generate charts (efficient frontier, allocation pie chart, correlation heatmap)

### Switch to Chinese
```
/lang zh
```

Then use commands in Chinese interface:
```
/optimize BTC ETH SOL
```

## Troubleshooting

### "TELEGRAM_BOT_TOKEN not found"
- Make sure `.env` file exists in the project root
- Verify the token is correctly copied (no extra spaces)
- Check that `TELEGRAM_BOT_TOKEN=` line is not commented out

### "ModuleNotFoundError"
- Ensure you ran `pip install -r requirements.txt`
- Make sure you're in the project root directory

### Rate limit errors from CoinGecko
- Wait a few minutes between requests
- Get a free API key from https://www.coingecko.com/api/pricing
- Add it to `.env`: `COINGECKO_API_KEY=your_key`

### Charts not generating
- Check that matplotlib is installed: `pip install matplotlib`
- Verify you have write permissions in the project directory

## Next Steps

1. **Customize Supported Coins**: Edit `src/config/constants.py` to add more cryptocurrencies
2. **Adjust Optimization Parameters**: Modify constants in `src/config/constants.py`
3. **Add More Languages**: Extend translations in `src/i18n/translations.py`
4. **Deploy to Production**: Consider deploying to a cloud server for 24/7 operation

## Command Reference

| Command | Description | Example |
|---------|-------------|---------|
| `/start` | Start the bot | `/start` |
| `/help` | Show help | `/help` |
| `/lang` | Change language | `/lang en` or `/lang zh` |
| `/coins` | List supported coins | `/coins` |
| `/prices` | Get current prices | `/prices BTC ETH` |
| `/optimize` | Optimize portfolio | `/optimize BTC ETH SOL` |

## Support

For issues or questions:
1. Check the README.md for detailed documentation
2. Review docs/ARCHITECTURE.md for code structure
3. Check logs for error messages when running the bot

Happy optimizing! 🚀
