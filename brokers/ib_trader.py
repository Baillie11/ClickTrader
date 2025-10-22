"""Interactive Brokers trading adapter using ib_insync."""
import logging
from typing import Optional, Dict, List
from datetime import datetime
from ib_insync import IB, Stock, MarketOrder, LimitOrder, util
import pytz

logger = logging.getLogger(__name__)


class IBTrader:
    """Interactive Brokers trading adapter for ASX stocks."""
    
    def __init__(self, host='127.0.0.1', port=7497, client_id=1):
        """
        Initialize IB connection.
        
        Args:
            host: IB Gateway/TWS host (default: localhost)
            port: 7497 for paper trading, 7496 for live
            client_id: Unique client ID for this connection
        """
        self.host = host
        self.port = port
        self.client_id = client_id
        self.ib = IB()
        self.connected = False
        self.mode = 'PAPER' if port == 7497 else 'LIVE'
        
    def connect(self, timeout=10) -> bool:
        """
        Connect to IB Gateway/TWS.
        
        Returns:
            bool: True if connected successfully
        """
        try:
            if self.connected:
                logger.info("Already connected to IB")
                return True
                
            self.ib.connect(
                self.host,
                self.port,
                clientId=self.client_id,
                timeout=timeout,
                readonly=False
            )
            self.connected = True
            logger.info(f"Connected to IB {self.mode} on port {self.port}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to IB: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Disconnect from IB."""
        if self.connected:
            self.ib.disconnect()
            self.connected = False
            logger.info("Disconnected from IB")
    
    def is_connected(self) -> bool:
        """Check if connected to IB."""
        return self.connected and self.ib.isConnected()
    
    def get_quote(self, symbol: str) -> Optional[float]:
        """
        Get current price for a stock (ASX or US markets).
        
        Args:
            symbol: Stock symbol (e.g., 'BHP', 'AAPL')
            
        Returns:
            float: Current price or None if unavailable
        """
        try:
            if not self.is_connected():
                logger.warning("Not connected to IB")
                return None
            
            # Detect exchange - common ASX stocks vs US stocks
            # Try ASX first if it looks like an ASX symbol
            asx_stocks = ['BHP', 'CBA', 'WBC', 'NAB', 'CSL', 'WES', 'ANZ', 'MQG', 'WOW', 'TLS']
            
            if symbol in asx_stocks:
                contract = Stock(symbol, 'ASX', 'AUD')
            else:
                # US stocks - use SMART routing
                contract = Stock(symbol, 'SMART', 'USD')
            
            # Qualify contract
            qualified = self.ib.qualifyContracts(contract)
            if not qualified:
                logger.warning(f"Could not qualify contract for {symbol}")
                return None
            
            # Request delayed market data (free with paper trading)
            # Use reqMarketDataType(3) for delayed data, then request
            self.ib.reqMarketDataType(3)  # 1=Live, 2=Frozen, 3=Delayed, 4=Delayed frozen
            ticker = self.ib.reqMktData(contract, '', False, False)
            
            # Wait for data (timeout after 5 seconds)
            self.ib.sleep(3)
            
            # Try to get price
            price = None
            if ticker.marketPrice() and ticker.marketPrice() > 0:
                price = ticker.marketPrice()
            elif ticker.last and ticker.last > 0:
                price = ticker.last
            elif ticker.close and ticker.close > 0:
                price = ticker.close
            
            # Cancel market data subscription
            self.ib.cancelMktData(contract)
            
            if price:
                logger.debug(f"Got price for {symbol}: ${price:.2f}")
            else:
                logger.warning(f"No price data available for {symbol}")
                
            return price
            
        except Exception as e:
            logger.error(f"Error getting quote for {symbol}: {e}")
            return None
    
    def place_order(
        self,
        symbol: str,
        quantity: int,
        side: str,
        order_type: str = 'MARKET',
        limit_price: Optional[float] = None
    ) -> Optional[str]:
        """
        Place an order on ASX.
        
        Args:
            symbol: ASX stock symbol
            quantity: Number of shares (always positive)
            side: 'BUY' or 'SELL'
            order_type: 'MARKET' or 'LIMIT'
            limit_price: Limit price if order_type is LIMIT
            
        Returns:
            str: Order ID if successful, None otherwise
        """
        try:
            if not self.is_connected():
                logger.error("Not connected to IB - cannot place order")
                return None
            
            # Detect exchange - common ASX stocks vs US stocks
            asx_stocks = ['BHP', 'CBA', 'WBC', 'NAB', 'CSL', 'WES', 'ANZ', 'MQG', 'WOW', 'TLS']
            
            if symbol in asx_stocks:
                contract = Stock(symbol, 'ASX', 'AUD')
            else:
                contract = Stock(symbol, 'SMART', 'USD')
            
            self.ib.qualifyContracts(contract)
            
            # Create order
            action = side.upper()
            if order_type.upper() == 'MARKET':
                order = MarketOrder(action, quantity)
            elif order_type.upper() == 'LIMIT':
                if not limit_price:
                    logger.error("Limit price required for LIMIT orders")
                    return None
                order = LimitOrder(action, quantity, limit_price)
            else:
                logger.error(f"Unsupported order type: {order_type}")
                return None
            
            # Place order
            trade = self.ib.placeOrder(contract, order)
            
            logger.info(
                f"Placed {order_type} {side} order: {quantity} {symbol} "
                f"(Order ID: {trade.order.orderId})"
            )
            
            # Wait briefly for acknowledgment
            self.ib.sleep(1)
            
            return str(trade.order.orderId)
            
        except Exception as e:
            logger.error(f"Error placing order for {symbol}: {e}")
            return None
    
    def get_positions(self) -> List[Dict]:
        """
        Get current positions from IB.
        
        Returns:
            List of position dicts with symbol, quantity, avg_price, market_value
        """
        try:
            if not self.is_connected():
                logger.warning("Not connected to IB")
                return []
            
            positions = []
            for position in self.ib.positions():
                if position.contract.exchange == 'ASX':
                    positions.append({
                        'symbol': position.contract.symbol,
                        'quantity': int(position.position),
                        'avg_price': float(position.avgCost),
                        'market_value': float(position.position * position.avgCost)
                    })
            
            return positions
            
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return []
    
    def get_portfolio_value(self) -> Dict:
        """
        Get portfolio value and account info.
        
        Returns:
            Dict with equity, cash, buying_power
        """
        try:
            if not self.is_connected():
                return {'equity': 0.0, 'cash': 0.0, 'buying_power': 0.0}
            
            # Get account values
            account_values = self.ib.accountValues()
            
            equity = 0.0
            cash = 0.0
            buying_power = 0.0
            
            for item in account_values:
                if item.tag == 'NetLiquidation' and item.currency == 'AUD':
                    equity = float(item.value)
                elif item.tag == 'TotalCashValue' and item.currency == 'AUD':
                    cash = float(item.value)
                elif item.tag == 'BuyingPower' and item.currency == 'AUD':
                    buying_power = float(item.value)
            
            return {
                'equity': equity,
                'cash': cash,
                'buying_power': buying_power
            }
            
        except Exception as e:
            logger.error(f"Error getting portfolio value: {e}")
            return {'equity': 0.0, 'cash': 0.0, 'buying_power': 0.0}
    
    def is_market_open(self) -> bool:
        """
        Check if ASX is currently open.
        
        ASX regular hours: 10:00 AM - 4:00 PM Sydney time, Monday-Friday.
        
        Returns:
            bool: True if market is open
        """
        try:
            sydney_tz = pytz.timezone('Australia/Sydney')
            now = datetime.now(sydney_tz)
            
            # Check if weekend
            if now.weekday() >= 5:  # Saturday=5, Sunday=6
                return False
            
            # Check if within trading hours (10:00 - 16:00)
            market_open = now.replace(hour=10, minute=0, second=0, microsecond=0)
            market_close = now.replace(hour=16, minute=0, second=0, microsecond=0)
            
            return market_open <= now <= market_close
            
        except Exception as e:
            logger.error(f"Error checking market hours: {e}")
            return False
    
    def validate_symbol(self, symbol: str) -> bool:
        """
        Validate if symbol exists and is tradeable on ASX.
        
        Args:
            symbol: Stock symbol to validate
            
        Returns:
            bool: True if valid and tradeable
        """
        try:
            if not self.is_connected():
                logger.warning("Not connected to IB - cannot validate symbol")
                return False
            
            contract = Stock(symbol.upper(), 'ASX', 'AUD')
            contracts = self.ib.qualifyContracts(contract)
            
            return len(contracts) > 0
            
        except Exception as e:
            logger.error(f"Error validating symbol {symbol}: {e}")
            return False
