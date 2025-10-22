"""
Batch quote snapshot with yfinance
---------------------------------
pip install --upgrade yfinance pandas
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timezone

# --- corrections -------------------------------------------------
SYMBOL_CORRECTIONS = {"FB": "META"}

STOCKS = [
    {"symbol": "AAPL",  "name": "Apple Inc."},
    {"symbol": "MSFT",  "name": "Microsoft Corporation"},
    {"symbol": "GOOGL", "name": "Alphabet Inc."},
    {"symbol": "AMZN",  "name": "Amazon.com Inc."},
    {"symbol": "TSLA",  "name": "Tesla Inc."},
    {"symbol": "FB",    "name": "Meta Platforms Inc."},
    {"symbol": "NFLX",  "name": "Netflix Inc."},
    {"symbol": "NVDA",  "name": "NVIDIA Corporation"},
    {"symbol": "JPM",   "name": "JPMorgan Chase & Co."},
    {"symbol": "V",     "name": "Visa Inc."},
    {"symbol": "WMT",   "name": "Walmart Inc."},
    {"symbol": "DIS",   "name": "The Walt Disney Company"},
    {"symbol": "PG",    "name": "Procter & Gamble Co."},
    {"symbol": "KO",    "name": "The Coca‑Cola Company"},
]

# --- build the ticker list --------------------------------------
tickers = [
    SYMBOL_CORRECTIONS.get(item["symbol"], item["symbol"])
    for item in STOCKS
]

# --- fetch latest close (1‑day download gives the current session) ------------
# You can set interval="1m" for true intraday, but that needs an active market.
data = yf.download(
    tickers=" ".join(tickers),
    period="1d",
    interval="1d",
    group_by="ticker",
    threads=True,
    progress=False,          # suppress tqdm bar
)

# --- reshape so we have one row per symbol ----------------------
# data is a multi‑index DataFrame when multiple tickers are returned
last_close = (
    data.stack(level=0)          # pivot outer columns into rows
         .reset_index()          # turn the index into columns
         .loc[:, ["level_1", "Close"]]
         .rename(columns={"level_1": "Actual Symbol", "Close": "Price (USD)"})
         .set_index("Actual Symbol")
)

# --- assemble final table ---------------------------------------
rows = []
for item in STOCKS:
    orig = item["symbol"]
    actual = SYMBOL_CORRECTIONS.get(orig, orig)
    price = last_close.at[actual, "Price (USD)"] if actual in last_close.index else None
    rows.append(
        {
            "Symbol": orig,
            "Actual Symbol": actual,
            "Company": item["name"],
            "Price (USD)": f"{price:.2f}" if price else "N/A",
        }
    )

df = pd.DataFrame(rows)

timestamp = datetime.now(timezone.utc).strftime("%Y‑%m‑%d %H:%M UTC")
print(f"\n📈 Latest snapshot from Yahoo Finance — {timestamp}\n")
print(df.to_string(index=False))

# --- optional: HTML for Flask/Jinja ------------------------------------------
# (e.g. return this string from a route or pass it to render_template)
html_table = df.to_html(classes="table table-striped", index=False, border=0)
