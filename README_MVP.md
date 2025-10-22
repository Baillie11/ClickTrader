# ClickTrader MVP - ASX Automated Trading

**Single-user, ASX-focused automated trading bot using Interactive Brokers**

## ✨ Features

- ✅ **Threshold-based automated trading** on ASX stocks
- ✅ **Interactive Brokers integration** (Paper & Live trading)
- ✅ **Real-time price updates** via WebSocket (SocketIO)
- ✅ **Background scheduler** checks trading conditions every minute
- ✅ **Risk management** - max order value, position limits, daily trade limits
- ✅ **Trade history & audit log**
- ✅ **Portfolio tracking** with real-time P/L

## 📋 Prerequisites

1. **Python 3.11+**
2. **Interactive Brokers Account** with TWS or IB Gateway installed
3. **Market data subscription** (if trading outside of delayed quotes)

## 🚀 Quick Start

### 1. Install Dependencies

```powershell
cd C:\Users\andre\OneDrive\Projects\flask\ClickTrader
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment

```powershell
copy .env.example .env
# Edit .env with your settings (SECRET_KEY is important!)
```

### 3. Start IB Gateway/TWS

**For Paper Trading (Recommended to start):**
- Open IB Gateway or TWS
- Log in to your **paper trading account**
- Go to **Edit → Global Configuration → API → Settings**
- Enable "Enable ActiveX and Socket Clients"
- Set Socket port to **7497**
- Enable "Allow connections from localhost only" (for security)
- Disable "Read-Only API" (we need to place orders)
- Click OK and restart Gateway/TWS

**For Live Trading (⚠️ REAL MONEY):**
- Same steps but use port **7496**
- ⚠️ **BE EXTREMELY CAREFUL** - this trades with real money!

### 4. Initialize Database

```powershell
.\.venv\Scripts\python.exe app_new.py
# This will create the database and start the app
```

### 5. Access the App

Open browser: **http://localhost:5000**

## 📖 Usage Guide

### Initial Setup

1. **Go to Settings** (⚙️ button in top right)
2. Configure IB settings:
   - Host: `127.0.0.1` (localhost)
   - Port: `7497` for paper,  `7496` for live
3. Set risk limits:
   - Max Order Value: e.g., $10,000
   - Max Position Value: e.g., $50,000
   - Max Daily Trades: e.g., 20
4. **Keep "Enable Automated Trading" OFF** until you've tested
5. Save settings

### Adding Stocks

1. On the dashboard, use the "Add Stock" form
2. Enter:
   - **Symbol**: ASX stock code (e.g., `BHP`, `CBA`, `WES`)
   - **Buy Threshold**: Price below which to buy (e.g., `40.00`)
   - **Sell Threshold**: Price above which to sell (e.g., `45.00`)
   - **Quantity**: Number of shares to trade (e.g., `10`)
3. Click "➕ Add"

### Testing (Paper Trading)

1. Add a stock with realistic thresholds
2. Leave "Enable Automated Trading" **OFF**
3. Watch the dashboard - prices should update every 30 seconds
4. Check IB Gateway to confirm connection
5. When ready to test automation:
   - Go to Settings
   - Check "Enable Automated Trading"
   - Save
   - The bot will now check conditions every minute

### How It Works

**Buy Signal:**
- Current price < Buy Threshold
- You don't own any shares
- Within risk limits
- Market is open
→ Bot places BUY order

**Sell Signal:**
- Current price > Sell Threshold
- You own shares
- Market is open
→ Bot places SELL order for all shares

**Safety Features:**
- ✅ Only trades during ASX hours (10 AM - 4 PM Sydney time, Mon-Fri)
- ✅ Respects daily trade limits
- ✅ Checks order value against max limits
- ✅ Verifies buying power before orders
- ✅ Logs all trades to database and file

## 🗂️ File Structure

```
ClickTrader/
├── app_new.py              # Main application (USE THIS)
├── config.py               # Configuration
├── extensions.py           # Flask extensions
├── models.py               # Database models
├── brokers/
│   └── ib_trader.py       # IB adapter
├── trading/
│   └── engine.py          # Trading logic
├── services/
│   └── market_data.py     # Price fetching
├── templates/
│   ├── index_new.html     # Dashboard (USE THIS)
│   └── settings.html      # Settings page
├── logs/                   # Application logs
└── click_trader.db        # SQLite database
```

## ⚠️ Important Notes

### Paper Trading vs Live

| Feature | Paper (Port 7497) | Live (Port 7496) |
|---------|-------------------|------------------|
| Money | Simulated | **REAL MONEY** |
| Orders | Paper account | Your real account |
| Risk | None | **FINANCIAL RISK** |
| Testing | ✅ Safe | ❌ Dangerous |

**ALWAYS test thoroughly with paper trading first!**

### ASX-Specific Notes

- IB uses **plain symbols** for ASX (e.g., `BHP` not `BHP.AX`)
- Market hours: **10:00 AM - 4:00 PM Sydney time**
- Currency: **AUD**
- Bot automatically checks if market is open

### Common Issues

**"Not connected to IB"**
- Make sure IB Gateway/TWS is running
- Check API settings are enabled
- Verify port number (7497 for paper, 7496 for live)
- Try restarting Gateway/TWS

**"No price data available"**
- Check you have market data subscriptions
- IB may require live data subscriptions for some stocks
- Delayed data may not work for all symbols

**"Failed to place order"**
- Check you have buying power
- Verify the stock symbol is correct
- Ensure market is open
- Check order value is within limits

## 🛡️ Safety Checklist

Before enabling automated trading:

- [ ] Using paper trading account (port 7497)
- [ ] Tested stock symbols work and prices update
- [ ] Risk limits are set appropriately
- [ ] Understand buy/sell thresholds
- [ ] Watched the bot for a few cycles with automation OFF
- [ ] Checked IB Gateway logs for errors
- [ ] Have a way to quickly stop the app if needed

## 🚨 Emergency Stop

**To stop automated trading immediately:**

1. Go to Settings → Uncheck "Enable Automated Trading" → Save
2. Or close the ClickTrader app (Ctrl+C in terminal)
3. Or close IB Gateway/TWS

## 📊 Monitoring

- **Dashboard**: Real-time view of positions, prices, and recent trades
- **Logs**: `logs/clicktrader.log` - detailed application logs
- **Database**: `click_trader.db` - all trades and history
- **IB Gateway**: Shows actual order status

## 🔧 Development

To run in debug mode:

```powershell
$env:FLASK_DEBUG="True"
.\.venv\Scripts\python.exe app_new.py
```

## 📝 License

MIT License - use at your own risk. No warranty provided.

## ⚠️ Disclaimer

**THIS SOFTWARE IS PROVIDED FOR EDUCATIONAL PURPOSES ONLY.**

- Not financial advice
- No guarantee of profits
- You can lose money
- Test thoroughly before live trading
- Author not responsible for losses
- Algorithmic trading carries significant risk

**USE AT YOUR OWN RISK!**
