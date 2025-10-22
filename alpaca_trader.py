import alpaca_trade_api as tradeapi
import os
from dotenv import load_dotenv
import logging
from datetime import datetime, time
import pytz

# Load environment variables
load_dotenv()

class AlpacaTrader:
    def __init__(self):
        self.api = None
        self.connected = False
        self.setup_logging()
        self.sydney_tz = pytz.timezone('Australia/Sydney')
        self.ny_tz = pytz.timezone('America/New_York')

    def setup_logging(self):
        self.logger = logging.getLogger('alpaca_trader')
        self.logger.setLevel(logging.INFO)
        handler = logging.FileHandler('logs/alpaca_trader.log')
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def is_market_open(self, market='US'):
        """Check if the market is currently open"""
        try:
            market = market.upper()
            self.logger.info(f"Checking market status for {market}")
            
            # For US markets (NYSE/NASDAQ), use Alpaca's clock
            if market in ['NYSE', 'NASDAQ', 'US', 'NY']:
                self.logger.info(f"Using Alpaca clock for US market check")
                clock = self.api.get_clock()
                is_open = clock.is_open
                self.logger.info(f"US market status from Alpaca: {'open' if is_open else 'closed'}")
                return is_open
            # For ASX, always return True
            elif market == 'ASX':
                self.logger.info("ASX market check disabled - always returning open")
                return True
            else:
                self.logger.error(f"Unknown market: {market}")
                return False
        except Exception as e:
            self.logger.error(f"Error checking market status for {market}: {str(e)}")
            return False

    def connect(self):
        try:
            # Initialize Alpaca API
            self.api = tradeapi.REST(
                key_id=os.getenv('ALPACA_API_KEY'),
                secret_key=os.getenv('ALPACA_SECRET_KEY'),
                base_url=os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets'),  # Use paper trading by default
                api_version='v2'
            )
            
            # Test connection by getting account info
            account = self.api.get_account()
            self.connected = True
            self.logger.info(f"Successfully connected to Alpaca. Account status: {account.status}")
            return True
        except Exception as e:
            self.logger.error(f"Connection error: {str(e)}")
            return False

    def place_order(self, symbol, quantity, order_type='market', limit_price=None, market='US'):
        if not self.connected:
            self.logger.error("Not connected to Alpaca")
            return False

        self.logger.info(f"Attempting to place order - Symbol: {symbol}, Initial Quantity: {quantity}, Order Type: {order_type}, Market: {market}")

        # Check market status with the provided market parameter
        market_status = self.is_market_open(market)
        self.logger.info(f"Market status check for {market}: {'open' if market_status else 'closed'}")
        
        if not market_status:
            self.logger.error(f"{market.upper()} market is currently closed")
            return False

        try:
            # Add market suffix if needed
            if market.upper() == 'ASX' and not symbol.endswith('.AX'):
                symbol = f"{symbol}.AX"
                self.logger.info(f"Modified symbol for ASX: {symbol}")
            
            # Determine if this is a buy or sell order
            side = 'buy' if quantity > 0 else 'sell'
            quantity = abs(quantity)  # Convert to positive number
            self.logger.info(f"Order details - Side: {side}, Final Quantity: {quantity}")

            # Check available buying power for buy orders
            if side == 'buy':
                account = self.api.get_account()
                available_cash = float(account.buying_power)
                
                # Get current price to calculate total cost
                quote = self.api.get_latest_trade(symbol)
                total_cost = float(quote.price) * quantity
                
                if total_cost > available_cash:
                    self.logger.error(f"Insufficient funds - Required: ${total_cost:.2f}, Available: ${available_cash:.2f}")
                    return False
                
                self.logger.info(f"Sufficient funds available - Required: ${total_cost:.2f}, Available: ${available_cash:.2f}")
            
            # Create order
            if order_type == 'market':
                self.logger.info(f"Placing market order - Symbol: {symbol}, Quantity: {quantity}, Side: {side}")
                order = self.api.submit_order(
                    symbol=symbol,
                    qty=quantity,
                    side=side,
                    type='market',
                    time_in_force='day'
                )
            elif order_type == 'limit' and limit_price is not None:
                self.logger.info(f"Placing limit order - Symbol: {symbol}, Quantity: {quantity}, Side: {side}, Limit Price: {limit_price}")
                order = self.api.submit_order(
                    symbol=symbol,
                    qty=quantity,
                    side=side,
                    type='limit',
                    time_in_force='day',
                    limit_price=limit_price
                )
            else:
                self.logger.error(f"Invalid order type or missing limit price: {order_type}")
                return False
            
            self.logger.info(f"Order placed successfully: {side} {quantity} {symbol}")
            return True
        except Exception as e:
            self.logger.error(f"Order placement error: {str(e)}")
            self.logger.error(f"Order details at time of error - Symbol: {symbol}, Quantity: {quantity}, Side: {side}, Order Type: {order_type}")
            return False

    def get_portfolio_value(self):
        if not self.connected:
            self.logger.error("Not connected to Alpaca")
            return {'equity': 0.0, 'buying_power': 0.0}

        try:
            account = self.api.get_account()
            return {
                'equity': float(account.equity),
                'buying_power': float(account.buying_power),
                'cash': float(account.cash),
                'portfolio_value': float(account.portfolio_value)
            }
        except Exception as e:
            self.logger.error(f"Error getting portfolio value: {str(e)}")
            return {'equity': 0.0, 'buying_power': 0.0, 'cash': 0.0, 'portfolio_value': 0.0}

    def get_asx_price(self, symbol):
        """Get real-time price for an ASX stock"""
        if not self.connected:
            self.logger.error("Not connected to Alpaca")
            return None

        try:
            # Add .AX suffix for ASX stocks
            if not symbol.endswith('.AX'):
                symbol = f"{symbol}.AX"
            quote = self.api.get_latest_trade(symbol)
            return float(quote.price)
        except Exception as e:
            self.logger.error(f"Error getting price for {symbol}: {str(e)}")
            return None

    def disconnect(self):
        if self.connected:
            self.connected = False
            self.logger.info("Disconnected from Alpaca") 