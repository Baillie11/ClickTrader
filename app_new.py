"""ClickTrader - Automated ASX Trading Application."""
import os
import logging
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from config import config
from extensions import db, migrate, socketio, scheduler
from models import AppSettings, StockThreshold, Portfolio, TradeHistory
from brokers.ib_trader import IBTrader
from trading.engine import TradingEngine
from services.market_data import get_realtime_price

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/clicktrader.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Create logs directory
os.makedirs('logs', exist_ok=True)

# Global broker and engine instances
ib_trader = None
trading_engine = None


def create_app(config_name='default'):
    """Application factory."""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    socketio.init_app(app, async_mode='eventlet', cors_allowed_origins="*")
    
    with app.app_context():
        # Create tables
        db.create_all()
        
        # Initialize broker and trading engine
        init_broker_and_engine()
        
        # Start scheduler
        if not scheduler.running:
            scheduler.configure(timezone='UTC')
            scheduler.add_job(
                func=trading_check_job,
                trigger='interval',
                minutes=1,
                id='trading_check',
                replace_existing=True
            )
            # Disabled auto price updates due to event loop issues in background thread
            # Prices update on page refresh instead
            # scheduler.add_job(
            #     func=price_update_job,
            #     trigger='interval',
            #     seconds=30,
            #     id='price_updates',
            #     replace_existing=True
            # )
            scheduler.start()
            logger.info("Scheduler started")
    
    # Routes
    @app.route('/')
    def index():
        """Dashboard."""
        settings = AppSettings.get_settings()
        stocks = StockThreshold.query.all()
        portfolio = Portfolio.query.all()
        recent_trades = TradeHistory.query.order_by(TradeHistory.timestamp.desc()).limit(10).all()
        
        # Get portfolio value
        portfolio_value = 0.0
        buying_power = 0.0
        if ib_trader and ib_trader.is_connected():
            portfolio_info = ib_trader.get_portfolio_value()
            portfolio_value = portfolio_info['equity']
            buying_power = portfolio_info['buying_power']
        
        # Calculate current prices and values
        portfolio_data = []
        for item in portfolio:
            current_price = None
            if ib_trader and ib_trader.is_connected():
                current_price = get_realtime_price(ib_trader, item.symbol)
            
            portfolio_data.append({
                'symbol': item.symbol,
                'quantity': item.quantity,
                'avg_price': item.avg_price,
                'current_price': current_price,
                'value': (current_price * item.quantity) if current_price else 0,
                'pnl': ((current_price - item.avg_price) * item.quantity) if current_price else 0,
                'pnl_pct': (((current_price - item.avg_price) / item.avg_price) * 100) if current_price else 0
            })
        
        return render_template(
            'index_new.html',
            settings=settings,
            stocks=stocks,
            portfolio=portfolio_data,
            recent_trades=recent_trades,
            portfolio_value=portfolio_value,
            buying_power=buying_power,
            ib_connected=ib_trader.is_connected() if ib_trader else False,
            ib_mode=settings.ib_mode,
            market_open=ib_trader.is_market_open() if ib_trader else False
        )
    
    @app.route('/settings', methods=['GET', 'POST'])
    def settings_page():
        """Settings configuration."""
        settings = AppSettings.get_settings()
        
        if request.method == 'POST':
            try:
                # Update settings
                settings.automated_trading_enabled = request.form.get('automated_trading_enabled') == 'on'
                settings.check_interval_minutes = int(request.form.get('check_interval_minutes', 1))
                settings.ib_host = request.form.get('ib_host', '127.0.0.1')
                settings.ib_port = int(request.form.get('ib_port', 7497))
                settings.ib_mode = 'PAPER' if settings.ib_port == 7497 else 'LIVE'
                settings.max_order_value = float(request.form.get('max_order_value', 10000))
                settings.max_position_value = float(request.form.get('max_position_value', 50000))
                settings.max_daily_trades = int(request.form.get('max_daily_trades', 20))
                
                db.session.commit()
                
                # Reconnect broker with new settings
                init_broker_and_engine()
                
                flash('Settings updated successfully!', 'success')
            except Exception as e:
                logger.error(f"Error updating settings: {e}")
                flash(f'Error updating settings: {e}', 'error')
            
            return redirect(url_for('settings_page'))
        
        return render_template('settings.html', settings=settings)
    
    @app.route('/stocks/add', methods=['POST'])
    def add_stock():
        """Add stock threshold configuration."""
        try:
            symbol = request.form.get('symbol', '').upper().strip()
            buy_threshold = float(request.form.get('buy_threshold'))
            sell_threshold = float(request.form.get('sell_threshold'))
            quantity = int(request.form.get('quantity', 1))
            
            # Validate
            if not symbol:
                flash('Symbol is required', 'error')
                return redirect(url_for('index'))
            
            if buy_threshold >= sell_threshold:
                flash('Buy threshold must be less than sell threshold', 'error')
                return redirect(url_for('index'))
            
            # Check if already exists
            existing = StockThreshold.query.filter_by(symbol=symbol).first()
            if existing:
                flash(f'{symbol} already exists', 'error')
                return redirect(url_for('index'))
            
            # Create new stock threshold
            stock = StockThreshold(
                symbol=symbol,
                buy_threshold=buy_threshold,
                sell_threshold=sell_threshold,
                quantity=quantity,
                is_active=True
            )
            db.session.add(stock)
            db.session.commit()
            
            flash(f'Added {symbol} successfully!', 'success')
            
        except Exception as e:
            logger.error(f"Error adding stock: {e}")
            flash(f'Error adding stock: {e}', 'error')
        
        return redirect(url_for('index'))
    
    @app.route('/stocks/<int:stock_id>/delete', methods=['POST'])
    def delete_stock(stock_id):
        """Delete stock threshold."""
        try:
            stock = StockThreshold.query.get_or_404(stock_id)
            symbol = stock.symbol
            db.session.delete(stock)
            db.session.commit()
            flash(f'Deleted {symbol}', 'success')
        except Exception as e:
            logger.error(f"Error deleting stock: {e}")
            flash(f'Error: {e}', 'error')
        
        return redirect(url_for('index'))
    
    @app.route('/stocks/<int:stock_id>/toggle', methods=['POST'])
    def toggle_stock(stock_id):
        """Toggle stock active status."""
        try:
            stock = StockThreshold.query.get_or_404(stock_id)
            stock.is_active = not stock.is_active
            db.session.commit()
            status = 'enabled' if stock.is_active else 'disabled'
            flash(f'{stock.symbol} {status}', 'success')
        except Exception as e:
            logger.error(f"Error toggling stock: {e}")
            flash(f'Error: {e}', 'error')
        
        return redirect(url_for('index'))
    
    @app.route('/api/test-connection', methods=['POST'])
    def test_connection():
        """Test IB connection."""
        try:
            if ib_trader and ib_trader.is_connected():
                return jsonify({'success': True, 'message': f'Connected to IB {ib_trader.mode}'})
            else:
                success = init_broker_and_engine()
                if success:
                    return jsonify({'success': True, 'message': 'Connected successfully'})
                else:
                    return jsonify({'success': False, 'message': 'Failed to connect'}), 500
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/toggle-auto-trading', methods=['POST', 'OPTIONS'])
    def toggle_auto_trading():
        """Toggle automated trading on/off."""
        # Handle preflight
        if request.method == 'OPTIONS':
            response = jsonify({'status': 'ok'})
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Methods'] = 'POST'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
            return response
            
        try:
            logger.info("Toggle auto-trading request received")
            settings = AppSettings.get_settings()
            logger.info(f"Current setting: {settings.automated_trading_enabled}")
            
            settings.automated_trading_enabled = not settings.automated_trading_enabled
            db.session.commit()
            
            status = "enabled" if settings.automated_trading_enabled else "disabled"
            logger.info(f"Auto-trading {status}")
            
            response = jsonify({
                'success': True,
                'enabled': settings.automated_trading_enabled,
                'message': f'Auto-trading {status}'
            })
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response
        except Exception as e:
            logger.error(f"Error toggling auto-trading: {e}", exc_info=True)
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/get-price', methods=['POST'])
    def get_price():
        """Get current price for a symbol."""
        try:
            if not ib_trader or not ib_trader.is_connected():
                return jsonify({'success': False, 'message': 'Not connected to IB'}), 400
            
            data = request.get_json()
            symbol = data.get('symbol', '').upper().strip()
            
            if not symbol:
                return jsonify({'success': False, 'message': 'Symbol is required'}), 400
            
            # Get price
            price = get_realtime_price(ib_trader, symbol)
            
            if price:
                return jsonify({'success': True, 'price': price, 'symbol': symbol})
            else:
                return jsonify({'success': False, 'message': f'Could not get price for {symbol}'}), 404
                
        except Exception as e:
            logger.error(f"Error getting price: {e}")
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/manual-trade', methods=['POST'])
    def manual_trade():
        """Execute manual buy or sell order."""
        try:
            if not ib_trader or not ib_trader.is_connected():
                return jsonify({'success': False, 'message': 'Not connected to IB'}), 400
            
            data = request.get_json()
            symbol = data.get('symbol', '').upper().strip()
            quantity = int(data.get('quantity', 1))
            side = data.get('side', 'BUY').upper()  # BUY or SELL
            order_type = data.get('order_type', 'MARKET').upper()  # MARKET or LIMIT
            limit_price = data.get('limit_price')
            
            # Validate inputs
            if not symbol:
                return jsonify({'success': False, 'message': 'Symbol is required'}), 400
            
            if side not in ['BUY', 'SELL']:
                return jsonify({'success': False, 'message': 'Side must be BUY or SELL'}), 400
            
            if quantity <= 0:
                return jsonify({'success': False, 'message': 'Quantity must be positive'}), 400
            
            # Get current price for display
            current_price = get_realtime_price(ib_trader, symbol)
            if not current_price:
                return jsonify({'success': False, 'message': f'Could not get price for {symbol}'}), 400
            
            # Place order
            order_id = ib_trader.place_order(
                symbol=symbol,
                quantity=quantity,
                side=side,
                order_type=order_type,
                limit_price=limit_price
            )
            
            if not order_id:
                return jsonify({'success': False, 'message': 'Failed to place order'}), 500
            
            # Record trade in history
            trade = TradeHistory(
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=limit_price if order_type == 'LIMIT' else current_price,
                notes=f'Manual {order_type} order (Order ID: {order_id})'
            )
            db.session.add(trade)
            
            # Update portfolio if BUY
            if side == 'BUY':
                portfolio_item = Portfolio.query.filter_by(symbol=symbol).first()
                if portfolio_item:
                    # Update existing position
                    total_cost = (portfolio_item.avg_price * portfolio_item.quantity) + (current_price * quantity)
                    portfolio_item.quantity += quantity
                    portfolio_item.avg_price = total_cost / portfolio_item.quantity
                else:
                    # Create new position
                    portfolio_item = Portfolio(
                        symbol=symbol,
                        quantity=quantity,
                        avg_price=current_price
                    )
                    db.session.add(portfolio_item)
            elif side == 'SELL':
                portfolio_item = Portfolio.query.filter_by(symbol=symbol).first()
                if portfolio_item:
                    portfolio_item.quantity -= quantity
                    if portfolio_item.quantity <= 0:
                        db.session.delete(portfolio_item)
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': f'{side} order placed: {quantity} {symbol} @ ${current_price:.2f}',
                'order_id': order_id
            })
            
        except Exception as e:
            logger.error(f"Error in manual trade: {e}")
            return jsonify({'success': False, 'message': str(e)}), 500
    
    # SocketIO events
    @socketio.on('connect')
    def handle_connect():
        """Handle client connection."""
        logger.info("Client connected")
        emit_dashboard_update()
    
    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle client disconnection."""
        logger.info("Client disconnected")
    
    return app


def init_broker_and_engine():
    """Initialize broker and trading engine."""
    global ib_trader, trading_engine
    
    try:
        settings = AppSettings.get_settings()
        
        # Disconnect existing broker
        if ib_trader:
            ib_trader.disconnect()
        
        # Create new broker
        ib_trader = IBTrader(
            host=settings.ib_host,
            port=settings.ib_port,
            client_id=settings.ib_client_id
        )
        
        # Connect
        if ib_trader.connect():
            logger.info(f"Connected to IB {ib_trader.mode}")
            trading_engine = TradingEngine(ib_trader)
            return True
        else:
            logger.error("Failed to connect to IB")
            return False
            
    except Exception as e:
        logger.error(f"Error initializing broker: {e}")
        return False


def trading_check_job():
    """Background job to check trading conditions."""
    try:
        if trading_engine:
            with app.app_context():
                trading_engine.check_trading_conditions()
    except Exception as e:
        logger.error(f"Error in trading check job: {e}")


def price_update_job():
    """Background job to push price updates via SocketIO."""
    try:
        with app.app_context():
            emit_dashboard_update()
    except Exception as e:
        logger.error(f"Error in price update job: {e}")


def emit_dashboard_update():
    """Emit dashboard data update to all connected clients."""
    try:
        if not ib_trader or not ib_trader.is_connected():
            return
        
        # Run IB operations in its own thread to avoid event loop issues
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            # No event loop in current thread, skip this update
            logger.debug("Skipping dashboard update - no event loop available")
            return
        
        stocks = StockThreshold.query.filter_by(is_active=True).all()
        stock_prices = {}
        
        for stock in stocks:
            try:
                price = get_realtime_price(ib_trader, stock.symbol)
                if price:
                    stock_prices[stock.symbol] = {
                        'price': price,
                        'buy_threshold': stock.buy_threshold,
                        'sell_threshold': stock.sell_threshold
                    }
            except Exception as e:
                logger.debug(f"Could not get price for {stock.symbol}: {e}")
                continue
        
        portfolio_value = ib_trader.get_portfolio_value()
        
        socketio.emit('dashboard_update', {
            'stock_prices': stock_prices,
            'portfolio_value': portfolio_value['equity'],
            'buying_power': portfolio_value['buying_power'],
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error emitting dashboard update: {e}")


# Create app instance
app = create_app()


if __name__ == '__main__':
    # Run with SocketIO
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, use_reloader=False)
