# 🧪 ClickTrader MVP Testing Checklist

## Pre-Flight Checks

### Environment
- [ ] Python 3.11+ installed (`python --version`)
- [ ] Virtual environment created (`.venv` folder exists)
- [ ] All dependencies installed (`pip list` shows flask, ib-insync, etc.)
- [ ] `.env` file exists with SECRET_KEY set

### Interactive Brokers
- [ ] IB account created (paper trading account)
- [ ] IB Gateway or TWS installed
- [ ] Know your login credentials
- [ ] Have paper trading credentials separate from live

## Phase 1: Basic Startup (5 minutes)

### 1.1 Start IB Gateway (Paper Trading)
- [ ] Open IB Gateway
- [ ] Select **Paper Trading** account
- [ ] Login successfully
- [ ] Gateway shows "Connected" status

### 1.2 Configure IB API
- [ ] Edit → Global Configuration → API → Settings
- [ ] ✅ "Enable ActiveX and Socket Clients" is checked
- [ ] ✅ Socket port is **7497**
- [ ] ✅ "Allow connections from localhost only" is checked
- [ ] ❌ "Read-Only API" is UNCHECKED
- [ ] Click OK
- [ ] Restart IB Gateway if prompted

### 1.3 Start ClickTrader
```powershell
cd C:\Users\andre\OneDrive\Projects\flask\ClickTrader
.\start.ps1
```

- [ ] App starts without Python errors
- [ ] See "Scheduler started" in console
- [ ] No critical errors in startup logs
- [ ] Console shows "Running on http://0.0.0.0:5000"

### 1.4 Access Dashboard
- [ ] Open browser to http://localhost:5000
- [ ] Dashboard loads successfully
- [ ] Status bar visible at top
- [ ] **"IB Connection"** badge shows **"Connected (PAPER)"** in green
- [ ] **"Market"** shows correct status (OPEN or CLOSED based on time)
- [ ] **"Auto-Trading"** shows **"OFF"** in red

**✅ If all Phase 1 checks pass, proceed to Phase 2**

## Phase 2: Configuration (5 minutes)

### 2.1 Access Settings
- [ ] Click **"⚙️ Settings"** button
- [ ] Settings page loads
- [ ] Form shows all fields

### 2.2 Verify IB Settings
- [ ] IB Host shows: `127.0.0.1`
- [ ] IB Port shows: `7497 (Paper Trading)` selected
- [ ] Current Mode shows: **"📝 PAPER TRADING"** in green

### 2.3 Configure Risk Limits
Set conservative test limits:
- [ ] Max Order Value: `$1,000`
- [ ] Max Position Value: `$5,000`
- [ ] Max Daily Trades: `5`

### 2.4 Automation Status
- [ ] **"Enable Automated Trading"** is UNCHECKED
- [ ] Check Interval shows: `1` minute

### 2.5 Save Settings
- [ ] Click **"💾 Save Settings"**
- [ ] See success message: "Settings updated successfully!"
- [ ] Redirected back to dashboard

**✅ If all Phase 2 checks pass, proceed to Phase 3**

## Phase 3: Add Test Stock (10 minutes)

### 3.1 Choose Test Stock
Pick a liquid ASX stock (examples):
- BHP (BHP Billiton)
- CBA (Commonwealth Bank)
- WES (Wesfarmers)

**For this test, we'll use BHP as an example.**

### 3.2 Check Current Price
- [ ] Note current time (is ASX open? 10 AM - 4 PM Sydney time)
- [ ] If market is CLOSED, that's OK - we can still test connectivity
- [ ] If market is OPEN, prices will update live

### 3.3 Add Stock with Safe Thresholds
In the "Add Stock" form on dashboard:

**Example for BHP (adjust based on current price):**
- Symbol: `BHP`
- Buy Threshold: `$38.00` (intentionally below current price)
- Sell Threshold: `$50.00` (intentionally above current price)
- Quantity: `1`

- [ ] Fill in form
- [ ] Click **"➕ Add"**
- [ ] See success message: "Added BHP successfully!"
- [ ] Stock appears in "Monitored Stocks & Thresholds" table

### 3.4 Verify Stock Display
In the stock table, check:
- [ ] Symbol shows: **BHP**
- [ ] Current Price shows: **"-"** initially, then updates to price
- [ ] Buy < shows: **$38.00**
- [ ] Sell > shows: **$50.00**
- [ ] Qty shows: **1**
- [ ] Status badge shows: **"Active"** in green

### 3.5 Wait for Price Update (30 seconds)
- [ ] Wait 30-60 seconds
- [ ] **Current Price** column updates from "-" to actual price (e.g., "$43.25")
- [ ] If market is closed, price shows last close price
- [ ] Check browser console (F12) - should see "Dashboard update received"

**✅ If stock price appears, IB connection is working correctly!**

## Phase 4: Monitor Real-Time Updates (5 minutes)

### 4.1 Watch Price Updates
- [ ] Open browser developer console (F12)
- [ ] Go to Console tab
- [ ] Should see messages every 30 seconds: `"Dashboard update received"`
- [ ] Stock price in table updates automatically
- [ ] No error messages in console

### 4.2 Check SocketIO Connection
In browser console, look for:
- [ ] `"Connected to server"`
- [ ] No `"Disconnected from server"` errors
- [ ] Green pulsing indicator next to "Live Updates" on dashboard

### 4.3 Verify Portfolio Summary
- [ ] **Portfolio Value** shows dollar amount (from IB account)
- [ ] **Buying Power** shows dollar amount (your available cash)
- [ ] Both values are reasonable numbers (not $0.00 or errors)

**✅ If real-time updates working, proceed to Phase 5**

## Phase 5: Test Manual Stock Operations (5 minutes)

### 5.1 Toggle Stock Active/Inactive
- [ ] Click **"Toggle"** button for BHP
- [ ] Status badge changes from "Active" (green) to "Inactive" (red)
- [ ] See flash message: "BHP disabled"
- [ ] Click **"Toggle"** again
- [ ] Status changes back to "Active" (green)
- [ ] See flash message: "BHP enabled"

### 5.2 Add Second Stock (Optional)
- [ ] Add another stock (e.g., CBA)
- [ ] Verify it appears in table
- [ ] Verify its price updates

### 5.3 Delete Test Stock (Don't delete BHP yet)
If you added a second stock:
- [ ] Click **"Delete"** button
- [ ] Confirm deletion in popup
- [ ] Stock removed from table
- [ ] See flash message: "Deleted [SYMBOL]"

**✅ If all operations work, proceed to Phase 6**

## Phase 6: Automation Test (DRY RUN - 10 minutes)

**⚠️ IMPORTANT: This tests automation with AUTO-TRADING OFF**

### 6.1 Check Prerequisites
- [ ] BHP is **"Active"** in stock table
- [ ] Current price is ABOVE $38.00 (buy threshold) - won't trigger buy
- [ ] Current price is BELOW $50.00 (sell threshold) - won't trigger sell
- [ ] We own 0 shares of BHP (check "Current Positions" panel)

### 6.2 Watch Logs (Optional but Recommended)
Open new PowerShell terminal:
```powershell
cd C:\Users\andre\OneDrive\Projects\flask\ClickTrader
Get-Content logs\clicktrader.log -Tail 20 -Wait
```

- [ ] Logs are readable
- [ ] See periodic "Checking X active stocks" messages (every minute)
- [ ] See "ASX market is closed" if outside trading hours
- [ ] OR see "Checking conditions for BHP" if market open

### 6.3 Verify No Trades Execute
- [ ] "Recent Trades" table remains empty
- [ ] "Current Positions" shows no positions
- [ ] Automation is OFF, so nothing should trade

**✅ System is monitoring correctly without trading**

## Phase 7: Enable Automation (OPTIONAL - Advanced)

**⚠️ ONLY do this if you're confident and want to test actual order placement**

### 7.1 Pre-Automation Checklist
- [ ] Using **PAPER TRADING** (port 7497)
- [ ] Stock thresholds are set SAFELY (won't trigger immediately)
- [ ] Risk limits are set conservatively
- [ ] Understand what will happen if price crosses threshold
- [ ] Monitoring IB Gateway for order confirmations
- [ ] Know how to stop automation (Settings → uncheck)

### 7.2 Enable Automation
- [ ] Go to Settings
- [ ] Check **"Enable Automated Trading"**
- [ ] Click **"💾 Save Settings"**
- [ ] See success message
- [ ] Return to dashboard
- [ ] "Auto-Trading" badge now shows **"ON"** in green

### 7.3 Monitor for 5 Minutes
- [ ] Watch logs: `logs\clicktrader.log`
- [ ] Every minute, see "Checking X active stocks for trading opportunities"
- [ ] See price checks: "BHP: Price=$X, Buy<$Y, Sell>$Z"
- [ ] If no trades expected, see "No action needed" in logs

### 7.4 Trigger a Test Trade (OPTIONAL - EXPERT ONLY)

**⚠️ DANGER: This will place an actual order in paper trading**

To test buy signal:
1. Adjust BHP buy threshold to ABOVE current price (e.g., current=$43, set buy=$44)
2. Save settings
3. Wait up to 1 minute
4. Should see BUY signal in logs
5. Trade appears in "Recent Trades"
6. Position appears in "Current Positions"
7. IB Gateway shows order confirmation

**DO NOT attempt this unless you fully understand the consequences!**

### 7.5 Disable Automation
- [ ] Go to Settings
- [ ] **UNCHECK** "Enable Automated Trading"
- [ ] Save
- [ ] "Auto-Trading" badge shows **"OFF"**
- [ ] Logs show "Automated trading is disabled"

**✅ If automation worked as expected, you're done!**

## Phase 8: Cleanup (2 minutes)

### 8.1 Stop Application
- [ ] Press Ctrl+C in terminal running ClickTrader
- [ ] App shuts down gracefully
- [ ] Scheduler stops
- [ ] No error messages during shutdown

### 8.2 Check Files Created
- [ ] `click_trader.db` exists (SQLite database)
- [ ] `logs/clicktrader.log` exists and has content
- [ ] No error files or crash dumps

### 8.3 Stop IB Gateway
- [ ] Close IB Gateway/TWS
- [ ] Gateway disconnects cleanly

## ✅ Final Validation

All phases complete? Check these final items:

- [ ] App starts and stops cleanly
- [ ] IB connection works (paper trading)
- [ ] Real-time price updates working
- [ ] Can add/remove/toggle stocks
- [ ] Settings save correctly
- [ ] Automation can be enabled/disabled
- [ ] Logs are generated and readable
- [ ] No critical errors occurred

## 🎉 Success Criteria

**MVP is validated if:**
1. ✅ All Phase 1-5 checks pass
2. ✅ Prices update in real-time
3. ✅ IB connection stable
4. ✅ Settings persist
5. ✅ Operations work (add/delete/toggle)

**Bonus: Automation validated if Phase 7 also passes**

## 📝 Common Issues Encountered

### Issue: "IB Connection: Disconnected"
**Fix:** 
- Ensure IB Gateway is running
- Check API settings enabled (port 7497)
- Restart IB Gateway
- Check firewall not blocking localhost

### Issue: Prices show "-" and never update
**Fix:**
- Check market is open (ASX 10 AM - 4 PM Sydney)
- If market closed, prices might not update
- Try different stock (BHP, CBA, WES are reliable)
- Check IB market data subscriptions

### Issue: SocketIO not connecting
**Fix:**
- Check browser console for errors
- Try different browser (Chrome/Edge)
- Check firewall/antivirus
- Restart app

### Issue: Settings don't save
**Fix:**
- Check for error messages
- Look at logs: `logs/clicktrader.log`
- Ensure database is writeable
- Check no other instance running

## 📊 Test Results Log

Document your test results:

**Date:** _______________
**Tester:** _______________

| Phase | Status | Notes |
|-------|--------|-------|
| 1. Basic Startup | ⬜ Pass / ⬜ Fail | |
| 2. Configuration | ⬜ Pass / ⬜ Fail | |
| 3. Add Stock | ⬜ Pass / ⬜ Fail | |
| 4. Real-Time Updates | ⬜ Pass / ⬜ Fail | |
| 5. Manual Operations | ⬜ Pass / ⬜ Fail | |
| 6. Automation (Dry Run) | ⬜ Pass / ⬜ Fail | |
| 7. Enable Automation | ⬜ Pass / ⬜ Fail / ⬜ Skipped | |
| 8. Cleanup | ⬜ Pass / ⬜ Fail | |

**Overall Result:** ⬜ MVP VALIDATED  ⬜ ISSUES FOUND

**Issues/Notes:**
________________________________________________________________
________________________________________________________________
________________________________________________________________

---

**Next Steps After Validation:**
- [ ] Read README_MVP.md thoroughly
- [ ] Review MVP_SUMMARY.md for features
- [ ] Understand risk management settings
- [ ] Practice with paper trading extensively
- [ ] Never rush to live trading!

**Good luck! 🚀**
