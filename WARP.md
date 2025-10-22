# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Essential Development Commands

### Application Setup and Running
```bash
# Create virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\activate                    # Windows
pip install -r requirements.txt

# Set up environment configuration
cp env.example .env
# Edit .env with your API keys and settings

# Initialize database
flask db init
flask db migrate -m "Initial migration"
flask db upgrade

# Run development server
python app.py
```

### Database Management
```bash
# Create new migration after model changes
flask db migrate -m "Description of changes"

# Apply migrations to database
flask db upgrade

# Rollback to previous migration
flask db downgrade

# View migration history
flask db history
```

### Testing and Code Quality
```bash
# Run the application in development mode
set FLASK_DEBUG=True && python app.py     # Windows
export FLASK_DEBUG=True && python app.py  # Unix

# Check price fetching functionality
# Navigate to /price-check endpoint to validate market data feeds
```

## Architecture Overview

ClickTrader is a Flask-based multi-broker trading platform with the following key architectural components:

### Core Trading System
- **TradingEngine** (`trading_engine.py`): Main orchestrator that handles order placement across multiple brokers
- **Multi-Broker Support**: Currently supports Alpaca, Interactive Brokers (IB), and Moomoo with a unified interface
- **Price Utilities** (`price_utils.py`): Centralized market data fetching using Yahoo Finance with fallback mechanisms

### Market Support
- **ASX**: Australian Securities Exchange (primary focus)
- **NYSE/NASDAQ**: US markets with predefined stock lists
- **Market Hours**: Timezone-aware trading hours validation with user-configurable timezones

### User Management & Security
- **User Authentication**: Session-based login with secure password hashing
- **CSRF Protection**: Flask-WTF integration for form security
- **Input Validation**: Comprehensive form validation using WTForms
- **Audit Logging**: Complete trading activity logging to files

### Data Architecture
- **SQLAlchemy Models**: 
  - `User`: User accounts with broker credentials and preferences
  - `UserPortfolio`: Individual stock holdings with purchase tracking
- **Database**: SQLite (development) with PostgreSQL production support
- **Migrations**: Flask-Migrate for schema version control

## Key Project Structure

```
ClickTrader/
├── app.py                 # Main Flask application with routes and business logic
├── trading_engine.py      # Multi-broker trading orchestration
├── price_utils.py         # Market data fetching utilities
├── forms.py              # WTForms validation classes
├── utils.py              # Utility functions
├── wsgi.py               # Production WSGI entry point
├── requirements.txt      # Python dependencies
├── env.example          # Environment variable template
├── migrations/          # Flask-Migrate database migrations
│   ├── alembic.ini
│   ├── env.py
│   └── script.py.mako
└── templates/           # Jinja2 HTML templates
    ├── base.html        # Base template with navigation
    ├── index.html       # Main portfolio dashboard
    ├── login.html       # User authentication
    ├── profile.html     # User settings and broker configuration
    └── price_check.html # Market data validation tool
```

### Adding New Broker Support
To add a new broker, extend the `TradingEngine` class:
1. Add broker credentials to `User` model
2. Implement broker-specific connection logic in `TradingEngine.__init__()`
3. Add broker option to `ProfileForm` choices
4. Update `get_broker_for_user()` function in `app.py`

## Database Models and Relationships

### User Model
- **Purpose**: Store user accounts with broker configurations
- **Key Fields**: `email`, `display_name`, `trading_platform`, `primary_market`, `timezone`
- **Broker Credentials**: Separate fields for Alpaca, IB, and Moomoo API keys
- **Relationships**: One-to-many with UserPortfolio

### UserPortfolio Model
- **Purpose**: Track individual stock holdings
- **Key Fields**: `symbol`, `quantity`, `purchase_price`, `purchase_date`
- **Relationships**: Many-to-one with User

### Migration Workflow
```bash
# After modifying models in app.py
flask db migrate -m "Add new broker support"
flask db upgrade
```

## Environment Configuration

### Required Variables
```bash
# Security (Required)
SECRET_KEY=your_secret_key_here_generate_with_secrets_token_hex_32

# Database
DATABASE_URL=sqlite:///click_trader.db  # or PostgreSQL URL for production

# Logging
LOG_FILE=logs/click_trader_log.txt
```

### Broker API Configuration (Optional - per user)
```bash
# Alpaca Trading
TRADING_PLATFORM=alpaca
ENDPOINT=https://paper-api.alpaca.markets/v2  # or live trading URL
ALPACA_API_KEY=your_alpaca_api_key
ALPACA_SECRET_KEY=your_alpaca_secret_key

# Interactive Brokers
IB_HOST=127.0.0.1
IB_PORT=7497     # 7497 for TWS, 7496 for IB Gateway
IB_CLIENT_ID=1

# Development
FLASK_DEBUG=False
FLASK_ENV=development
```

### Security Notes
- User-specific API keys are stored encrypted in the database, not environment variables
- The application supports both paper trading (default) and live trading configurations
- Session management uses secure keys with CSRF protection enabled

## Trading Features

### Order Execution Flow
1. User selects stock from market-specific dropdown (ASX/NYSE/NASDAQ)
2. Current price fetched via Yahoo Finance or broker API
3. Investment amount converted to share quantity
4. Market hours validation (except ASX which allows 24/7 for demo)
5. Order routed to configured broker (Alpaca/IB/Moomoo)
6. Portfolio updated on successful execution

### Real-time Price Integration
- Primary: Yahoo Finance API through `yfinance` library
- Fallback: Direct broker API for live pricing
- Market data includes price change calculations and trading hours
