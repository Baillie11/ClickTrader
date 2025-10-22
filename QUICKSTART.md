# 🚀 ClickTrader MVP - Quick Start

## 30-Second Overview

**ClickTrader** is a single-user automated trading bot for **ASX stocks** using **Interactive Brokers**.

- ✅ Paper trading by default (safe testing)
- ✅ Threshold-based strategy (buy low, sell high)
- ✅ Real-time price updates every 30 seconds
- ✅ Automated trading checks every minute
- ✅ Risk limits and safety controls

## Prerequisites

- ✅ Python 3.11+ already installed
- ✅ Dependencies already installed in `.venv`
- ⚠️ **Need**: Interactive Brokers account (paper trading)
- ⚠️ **Need**: IB Gateway or TWS installed and running

## How to Start (3 Steps)

### Step 1: Start IB Gateway (Paper Trading)

1. Open **IB Gateway** (or Trader Workstation)
2. Login with **paper trading** credentials
3. Enable API:
   - Edit → Global Configuration → API → Settings
   - ✅ Enable "Enable ActiveX and Socket Clients"
   - ✅ Port: **7497** (paper trading)
   - ✅ Allow localhost
   - ❌ Disable "Read-Only API"
   - Click OK, restart if prompted

### Step 2: Run ClickTrader

```powershell
cd C:\Users\andre\OneDrive\Projects\flask\ClickTrader
.\start.ps1
```

**OR:**

```powershell
.\.venv\Scripts\python.exe app_new.py
```

### Step 3: Open Dashboard

Browser: **http://localhost:5000**

- Should see "IB Connection: ✓ Connected (PAPER)" in green
- Auto-Trading will be OFF by default (safe)

## First Time Setup (5 minutes)

### 1. Configure Settings

Click **⚙️ Settings** button:
- Verify IB Port: **7497** (Paper Trading)
- Set risk limits:
  - Max Order Value: $1,000
  - Max Daily Trades: 5
- **Leave "Enable Automated Trading" OFF**
- Save

### 2. Add Your First Stock

On dashboard, use "Add Stock" form:
- Symbol: `BHP` (or CBA, WES, etc.)
- Buy Threshold: `$38.00` (below current price)
- Sell Threshold: `$50.00` (above current price)
- Quantity: `1`
- Click ➕ Add

### 3. Watch It Work

- Prices update every 30 seconds automatically
- Stock appears in "Monitored Stocks" table
- "Current Price" column shows live price
- Check "Current Positions" - should be empty

## How the Bot Works

### Trading Logic

**BUY when:**
- Current price drops **below** buy threshold
- You don't own any shares yet
- Within risk limits
- Market is open

**SELL when:**
- Current price rises **above** sell threshold
- You own shares
- Market is open

### Example

Stock: **BHP**
- Buy Threshold: **$40.00**
- Sell Threshold: **$45.00**
- Quantity: **10 shares**

**Scenario 1: Price drops to $39.50**
→ Bot BUYS 10 shares of BHP
→ Trade appears in "Recent Trades"
→ Position appears in "Current Positions"

**Scenario 2: Price rises to $45.50**
→ Bot SELLS all 10 shares of BHP
→ Profit calculated and shown
→ Position removed from portfolio

## Safety First! 🛡️

### Paper Trading (Default)

- Port 7497 = **Paper trading** (fake money)
- Safe to test and learn
- No financial risk
- Same interface as live trading

### When You're Ready to Test Automation

1. ✅ Tested with paper trading extensively
2. ✅ Understand thresholds and strategy
3. ✅ Set appropriate risk limits
4. ✅ Ready to monitor actively

**Then:**
- Go to Settings
- Check "Enable Automated Trading"
- Save
- Bot will check every minute and execute trades

**To Stop:**
- Settings → Uncheck "Enable Automated Trading"
- OR press Ctrl+C in terminal

## Key Files

| File | Purpose |
|------|---------|
| `app_new.py` | ⭐ Main application (RUN THIS) |
| `start.ps1` | Windows startup script |
| `README_MVP.md` | 📖 Full documentation |
| `MVP_SUMMARY.md` | Feature list and guide |
| `TESTING_CHECKLIST.md` | Systematic testing guide |
| `logs/clicktrader.log` | Application logs |
| `click_trader.db` | SQLite database |

## Dashboard Features

### Status Bar
- **IB Connection**: Green = connected, Red = disconnected
- **Market**: Open/Closed status (ASX 10 AM-4 PM Sydney)
- **Auto-Trading**: ON/OFF switch

### Main Sections
1. **Portfolio Summary**: Total value, buying power
2. **Monitored Stocks**: Symbols with thresholds
3. **Current Positions**: What you own right now
4. **Recent Trades**: Last 10 trades executed

### Real-Time Updates
- Prices refresh every 30 seconds
- Green pulsing dot = live connection
- No page refresh needed

## Common Questions

**Q: Is this safe?**
A: Yes, if you use paper trading (port 7497). It's simulated money.

**Q: Can I lose real money?**
A: Only if you switch to live trading (port 7496). Start with paper!

**Q: What stocks can I trade?**
A: Any ASX-listed stock (BHP, CBA, WES, ANZ, etc.)

**Q: Do I need market data subscriptions?**
A: Depends on IB account. Paper trading usually has delayed data included.

**Q: Can I trade US stocks?**
A: Not in this MVP - ASX only. (Can be added in future)

**Q: Can multiple people use it?**
A: Not in this MVP - single user only. (Can be added in future)

**Q: What strategies are available?**
A: Threshold-based only in MVP. (More strategies can be added)

## Troubleshooting

### "IB Connection: Disconnected"
**Fix:** Make sure IB Gateway is running, port 7497, API enabled

### Prices show "-" and don't update
**Fix:** Check market hours (10 AM-4 PM Sydney), try different stock

### Can't add stock
**Fix:** Make sure buy threshold < sell threshold, symbol is valid ASX code

### App won't start
**Fix:** Activate venv first: `.\.venv\Scripts\Activate.ps1`

## Stop the Bot

Press **Ctrl+C** in terminal where app is running.

OR close IB Gateway.

## Next Steps

1. ✅ Read `README_MVP.md` for detailed docs
2. ✅ Follow `TESTING_CHECKLIST.md` for systematic testing
3. ✅ Review `MVP_SUMMARY.md` for all features
4. ✅ Practice with paper trading extensively
5. ⚠️ Never rush to live trading!

## Emergency Contacts

**Stop Trading Immediately:**
1. Settings → Uncheck "Enable Automated Trading" → Save
2. Close ClickTrader (Ctrl+C)
3. Close IB Gateway

**Get Help:**
- Check logs: `logs/clicktrader.log`
- Review README_MVP.md
- Check IB Gateway messages

## ⚠️ Final Warning

**THIS IS TRADING SOFTWARE.**

- Start with PAPER TRADING only
- Test thoroughly before any live trading
- Set conservative risk limits
- Monitor actively when automation is ON
- You can lose money in live trading
- Not financial advice
- Use at your own risk

**Paper trading port: 7497 ✅**
**Live trading port: 7496 ⚠️**

---

**Good luck and trade responsibly!** 🚀

For full documentation, see: `README_MVP.md`
