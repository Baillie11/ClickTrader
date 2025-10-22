"""Core trading engine for automated threshold-based trading."""
import logging
from typing import Optional
from extensions import db
from models import AppSettings, StockThreshold, Portfolio, TradeHistory, DailyTradeCount
from brokers.ib_trader import IBTrader
from services.market_data import get_realtime_price

logger = logging.getLogger(__name__)


class TradingEngine:
    """Automated trading engine with risk management."""
    
    def __init__(self, ib_trader: IBTrader):
        """Initialize trading engine.
        
        Args:
            ib_trader: Connected IBTrader instance
        """
        self.ib = ib_trader
    
    def check_trading_conditions(self):
        """
        Check all active stocks against thresholds and execute trades.
        
        This is called periodically by the scheduler.
        """
        try:
            # Get settings
            settings = AppSettings.get_settings()
            
            # Check if automated trading is enabled
            if not settings.automated_trading_enabled:
                logger.debug("Automated trading is disabled")
                return
            
            # Check if market is open
            if not self.ib.is_market_open():
                logger.debug("ASX market is closed - skipping trading check")
                return
            
            # Check if we've hit daily trade limit
            today_trades = DailyTradeCount.get_today_count()
            if today_trades >= settings.max_daily_trades:
                logger.warning(
                    f"Daily trade limit reached ({today_trades}/{settings.max_daily_trades})"
                )
                return
            
            # Get all active stock thresholds
            active_stocks = StockThreshold.query.filter_by(is_active=True).all()
            
            if not active_stocks:
                logger.debug("No active stocks configured for trading")
                return
            
            logger.info(f"Checking {len(active_stocks)} active stocks for trading opportunities")
            
            # Check each stock
            for stock in active_stocks:
                try:
                    self._check_stock(stock, settings)
                except Exception as e:
                    logger.error(f"Error checking {stock.symbol}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error in check_trading_conditions: {e}")
    
    def _check_stock(self, stock: StockThreshold, settings: AppSettings):
        """
        Check a single stock and execute trade if threshold is met.
        
        Args:
            stock: StockThreshold instance
            settings: AppSettings instance
        """
        # Get current price
        current_price = get_realtime_price(self.ib, stock.symbol)
        
        if not current_price:
            logger.warning(f"Could not get price for {stock.symbol} - skipping")
            return
        
        logger.debug(
            f"{stock.symbol}: Price=${current_price:.2f}, "
            f"Buy<${stock.buy_threshold:.2f}, Sell>${stock.sell_threshold:.2f}"
        )
        
        # Get current position
        portfolio_item = Portfolio.query.filter_by(symbol=stock.symbol).first()
        current_quantity = portfolio_item.quantity if portfolio_item else 0
        
        # Decide action
        action = None
        if current_price < stock.buy_threshold and current_quantity == 0:
            # BUY signal - price dropped below buy threshold and we don't own any
            action = 'BUY'
        elif current_price > stock.sell_threshold and current_quantity > 0:
            # SELL signal - price rose above sell threshold and we own shares
            action = 'SELL'
        
        if not action:
            return  # No action needed
        
        # Execute trade
        if action == 'BUY':
            self._execute_buy(stock, current_price, settings)
        elif action == 'SELL':
            self._execute_sell(stock, portfolio_item, current_price, settings)
    
    def _execute_buy(self, stock: StockThreshold, price: float, settings: AppSettings):
        """Execute a BUY order."""
        try:
            symbol = stock.symbol
            quantity = stock.quantity
            
            # Risk check: order value
            order_value = price * quantity
            if order_value > settings.max_order_value:
                logger.warning(
                    f"Order value ${order_value:.2f} exceeds limit ${settings.max_order_value:.2f} "
                    f"for {symbol} - skipping"
                )
                return
            
            # Risk check: buying power
            portfolio_info = self.ib.get_portfolio_value()
            if order_value > portfolio_info['buying_power']:
                logger.warning(
                    f"Insufficient buying power for {symbol}: "
                    f"Need ${order_value:.2f}, have ${portfolio_info['buying_power']:.2f}"
                )
                return
            
            # Place order
            logger.info(f"🔵 BUY SIGNAL: {quantity} {symbol} @ ${price:.2f}")
            order_id = self.ib.place_order(
                symbol=symbol,
                quantity=quantity,
                side='BUY',
                order_type=stock.order_type
            )
            
            if not order_id:
                logger.error(f"Failed to place BUY order for {symbol}")
                return
            
            # Update portfolio
            portfolio_item = Portfolio.query.filter_by(symbol=symbol).first()
            if portfolio_item:
                # Update existing position
                total_cost = (portfolio_item.avg_price * portfolio_item.quantity) + (price * quantity)
                portfolio_item.quantity += quantity
                portfolio_item.avg_price = total_cost / portfolio_item.quantity
            else:
                # Create new position
                portfolio_item = Portfolio(
                    symbol=symbol,
                    quantity=quantity,
                    avg_price=price
                )
                db.session.add(portfolio_item)
            
            # Log trade
            trade = TradeHistory(
                symbol=symbol,
                side='BUY',
                quantity=quantity,
                price=price,
                order_type=stock.order_type,
                broker='IB',
                order_id=order_id,
                status='FILLED',
                portfolio_balance=portfolio_info['equity'],
                strategy='THRESHOLD',
                notes=f"Auto-buy: price ${price:.2f} < threshold ${stock.buy_threshold:.2f}"
            )
            db.session.add(trade)
            
            # Increment daily trade count
            DailyTradeCount.increment_today()
            
            db.session.commit()
            logger.info(f"✅ BUY executed: {quantity} {symbol} @ ${price:.2f}")
            
        except Exception as e:
            logger.error(f"Error executing BUY for {stock.symbol}: {e}")
            db.session.rollback()
    
    def _execute_sell(self, stock: StockThreshold, portfolio_item: Portfolio, price: float, settings: AppSettings):
        """Execute a SELL order."""
        try:
            symbol = stock.symbol
            quantity = portfolio_item.quantity
            
            # Place order
            logger.info(f"🔴 SELL SIGNAL: {quantity} {symbol} @ ${price:.2f}")
            order_id = self.ib.place_order(
                symbol=symbol,
                quantity=quantity,
                side='SELL',
                order_type=stock.order_type
            )
            
            if not order_id:
                logger.error(f"Failed to place SELL order for {symbol}")
                return
            
            # Calculate profit/loss
            profit = (price - portfolio_item.avg_price) * quantity
            profit_pct = ((price - portfolio_item.avg_price) / portfolio_item.avg_price) * 100
            
            # Update portfolio - remove position
            db.session.delete(portfolio_item)
            
            # Log trade
            portfolio_info = self.ib.get_portfolio_value()
            trade = TradeHistory(
                symbol=symbol,
                side='SELL',
                quantity=quantity,
                price=price,
                order_type=stock.order_type,
                broker='IB',
                order_id=order_id,
                status='FILLED',
                portfolio_balance=portfolio_info['equity'],
                strategy='THRESHOLD',
                notes=f"Auto-sell: price ${price:.2f} > threshold ${stock.sell_threshold:.2f}. "
                      f"P/L: ${profit:.2f} ({profit_pct:.1f}%)"
            )
            db.session.add(trade)
            
            # Increment daily trade count
            DailyTradeCount.increment_today()
            
            db.session.commit()
            logger.info(
                f"✅ SELL executed: {quantity} {symbol} @ ${price:.2f} "
                f"(P/L: ${profit:.2f}, {profit_pct:.1f}%)"
            )
            
        except Exception as e:
            logger.error(f"Error executing SELL for {stock.symbol}: {e}")
            db.session.rollback()
