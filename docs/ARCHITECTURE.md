# Project Architecture

This document describes the structure of the Crypto Portfolio Optimizer Bot project.

## Directory Structure

```
crypto_portfolio_bot/
├── main.py                      # Entry point
├── requirements.txt             # Python dependencies
├── .env.example                # Environment variables template
├── .gitignore
├── README.md                    # User documentation
├── docs/
│   ├── ARCHITECTURE.md         # This file
│   ├── DB_SETUP.md             # Database setup
│   ├── MULTI_WINDOW_COMPARISON.md # Time window comparison
│   ├── PORTFOLIO_INTERPRETATION.md # Results interpretation
│   ├── QUICKSTART.md           # Quick start guide
│   ├── STABILITY_OPTIMIZATION.md # Stability scoring system
│   └── WALLET_ANALYSIS_GUIDE.md # Complete wallet guide
├── src/
│   ├── __init__.py
│   ├── bot.py                  # Telegram bot handlers (~550 lines)
│   ├── config/                 # Configuration module
│   │   ├── __init__.py
│   │   ├── constants.py        # All application constants
│   │   └── settings.py         # Environment-based settings
│   ├── handlers/               # Modular command handlers
│   │   ├── __init__.py
│   │   ├── callbacks.py        # Button callback handlers
│   │   ├── market.py           # Market analysis handlers
│   │   ├── menu.py             # Menu navigation handlers
│   │   ├── portfolio.py        # Portfolio optimization handlers
│   │   ├── session.py          # User session management
│   │   └── wallet.py           # Wallet analysis handlers
│   ├── i18n/                   # Internationalization module
│   │   ├── __init__.py
│   │   └── translations.py     # Translation strings (EN/ZH)
│   ├── services/               # Core business logic
│   │   ├── __init__.py
│   │   ├── alert_scheduler.py  # Alert scheduling system
│   │   ├── data_fetcher.py     # Cryptocurrency data service
│   │   ├── ensemble_strategy.py # Multi-model ensemble strategy
│   │   ├── market_state.py     # Market state detection
│   │   ├── optimizer.py        # Portfolio optimization service
│   │   ├── portfolio_diagnostic.py # Portfolio diagnostic
│   │   ├── portfolio_strategies.py # Conservative/Balanced/Aggressive strategies
│   │   ├── rebalancing_alert.py # Rebalancing alert logic
│   │   ├── visualizer.py       # Chart visualization service
│   │   └── wallet_fetcher.py   # Wallet holdings fetching
│   └── utils/                  # Utility functions
│       ├── __init__.py
│       ├── async_http.py       # Async HTTP utilities
│       ├── db_store.py         # Database utilities
│       ├── fun_progress.py     # Progress tracking (simple)
│       ├── language_store.py   # Language preferences storage
│       ├── log_filters.py       # Log sanitization
│       ├── progress_tracker.py  # Progress tracking (advanced)
│       └── validators.py       # Input validation
└── tests/                      # Unit tests
    ├── __init__.py
    ├── test_db.py              # Database tests
    ├── test_i18n.py           # i18n tests
    └── test_optimizer.py       # Optimization tests
```

## Module Organization

### 1. Configuration (`src/config/`)

**Purpose**: Centralize all configuration and constants

- **`constants.py`**: Contains all application constants organized into classes:
  - `CryptoConstants`: CoinGecko API settings, supported coins
  - `PortfolioConstants`: Optimization parameters, risk-free rate, etc.
  - `BotConstants`: Telegram bot settings, command definitions
  - `VisualizationConstants`: Chart styling parameters
  - `APIConstants`: Request timeouts, retry settings

- **`settings.py`**: Loads environment variables and provides typed settings access

### 2. Internationalization (`src/i18n/`)

**Purpose**: Multi-language support (English and Chinese)

- **`translations.py`**: Multi-language string management

### 3. Handlers (`src/handlers/`)

**Purpose**: Telegram command and callback handlers, organized by functionality

| Handler | Description |
|---------|-------------|
| `menu.py` | Main menu navigation and help commands |
| `wallet.py` | Wallet analysis commands (`/wallet`) |
| `portfolio.py` | Portfolio optimization commands (`/optimize`) |
| `market.py` | Market analysis and opportunity scanning |
| `callbacks.py` | Button callback handlers |
| `session.py` | User session state management |

### 4. Services (`src/services/`)

**Purpose**: Core business logic separated into focused services

| Service | Description |
|---------|-------------|
| `data_fetcher.py` | CoinGecko API integration |
| `optimizer.py` | MPT-based portfolio optimization |
| `ensemble_strategy.py` | Multi-model ensemble (Mean-Variance + Risk Parity + Equal Weight) |
| `wallet_fetcher.py` | DeBank/Covalent/Etherscan API integration |
| `visualizer.py` | Chart generation (matplotlib) |
| `market_state.py` | Market condition detection |
| `portfolio_diagnostic.py` | Portfolio health analysis |
| `portfolio_strategies.py` | Conservative/Balanced/Aggressive strategies |
| `rebalancing_alert.py` | Deviation-based rebalancing alerts |
| `alert_scheduler.py` | Alert scheduling system |

### 5. Utils (`src/utils/`)

**Purpose**: Common utility functions

| Utility | Description |
|---------|-------------|
| `async_http.py` | Async HTTP utilities with SSL support |
| `db_store.py` | MySQL database utilities |
| `fun_progress.py` | Simple progress bar tracking |
| `progress_tracker.py` | Advanced multi-stage progress tracking |
| `language_store.py` | File-based language preferences |
| `log_filters.py` | Sensitive data sanitization |
| `validators.py` | Input validation utilities |

### 6. Bot (`src/bot.py`)

**Purpose**: Telegram bot initialization and configuration

- Initializes all handlers and services
- Configures Telegram Application
- Sets up logging and error handling
- Thin layer - delegates to handlers and services

**Commands**:
- `/start` - Welcome message
- `/help` - Help information
- `/lang` - Change language (en/zh)
- `/coins` - List supported cryptocurrencies
- `/prices` - Get current prices
- `/optimize` - Optimize portfolio
- `/wallet` - Analyze wallet

## Key Design Principles

### 1. Separation of Concerns
- Configuration separate from logic
- Business logic separate from presentation
- Data access separate from computation

### 2. Single Responsibility
- Each module/class has one reason to change
- Services are independent and testable
- Bot handlers focus on interaction, not computation

### 3. Dependency Direction
```
bot.py → handlers/* → services/* → config/*
                    → i18n/*
```
- Higher-level modules depend on lower-level modules
- No circular dependencies
- Services don't know about the bot

### 4. Configuration Over Code
- Magic numbers extracted to constants
- API endpoints in constants
- Styling parameters in constants
- Easy to tune behavior without code changes

## Testing

Tests are organized in `tests/` directory:
- `test_optimizer.py`: Tests core optimization functionality
- `test_i18n.py`: Tests internationalization
- `test_db.py`: Tests database utilities

Run tests:
```bash
python -m pytest tests/
```

## Benefits of This Structure

1. **Maintainability**: Easy to find and modify code
2. **Testability**: Services can be tested independently
3. **Extensibility**: Easy to add new features or languages
4. **Readability**: Clear organization and naming
5. **Reusability**: Services can be used outside bot context
6. **Internationalization**: Built-in multi-language support