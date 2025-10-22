"""Database models for ClickTrader."""
from datetime import datetime
from extensions import db


class AppSettings(db.Model):
    """Global application settings (single user)."""
    __tablename__ = 'app_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Trading automation
    automated_trading_enabled = db.Column(db.Boolean, default=False, nullable=False)
    check_interval_minutes = db.Column(db.Integer, default=1, nullable=False)
    
    # IB Broker settings
    ib_host = db.Column(db.String(100), default='127.0.0.1', nullable=False)
    ib_port = db.Column(db.Integer, default=7497, nullable=False)  # 7497=paper, 7496=live
    ib_client_id = db.Column(db.Integer, default=1, nullable=False)
    ib_mode = db.Column(db.String(10), default='PAPER', nullable=False)  # PAPER or LIVE
    
    # Risk management
    max_order_value = db.Column(db.Float, default=10000.0, nullable=False)
    max_position_value = db.Column(db.Float, default=50000.0, nullable=False)
    max_daily_trades = db.Column(db.Integer, default=20, nullable=False)
    
    # Timezone
    timezone = db.Column(db.String(50), default='Australia/Sydney', nullable=False)
    
    @staticmethod
    def get_settings():
        """Get or create settings."""
        settings = AppSettings.query.first()
        if not settings:
            settings = AppSettings()
            db.session.add(settings)
            db.session.commit()
        return settings


class StockThreshold(db.Model):
    """Stock buy/sell thresholds for automated trading."""
    __tablename__ = 'stock_thresholds'
    
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(10), nullable=False, unique=True)  # ASX symbols: BHP, CBA, etc.
    
    # Thresholds
    buy_threshold = db.Column(db.Float, nullable=False)
    sell_threshold = db.Column(db.Float, nullable=False)
    
    # Order settings
    quantity = db.Column(db.Integer, default=1, nullable=False)
    order_type = db.Column(db.String(10), default='MARKET', nullable=False)  # MARKET or LIMIT
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<StockThreshold {self.symbol}: Buy<{self.buy_threshold} Sell>{self.sell_threshold}>'


class Portfolio(db.Model):
    """Current portfolio holdings."""
    __tablename__ = 'portfolio'
    
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(10), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    avg_price = db.Column(db.Float, nullable=False)
    
    # Metadata
    first_purchase_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<Portfolio {self.symbol}: {self.quantity} @ ${self.avg_price:.2f}>'


class TradeHistory(db.Model):
    """Trade execution history and audit log."""
    __tablename__ = 'trade_history'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Trade details
    symbol = db.Column(db.String(10), nullable=False, index=True)
    side = db.Column(db.String(4), nullable=False)  # BUY or SELL
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    order_type = db.Column(db.String(10), nullable=False)
    
    # Execution details
    broker = db.Column(db.String(20), default='IB', nullable=False)
    order_id = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(20), default='FILLED', nullable=False)
    
    # Context
    portfolio_balance = db.Column(db.Float, nullable=True)
    strategy = db.Column(db.String(50), default='THRESHOLD', nullable=False)
    notes = db.Column(db.Text, nullable=True)
    
    # Timestamp
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def __repr__(self):
        return f'<Trade {self.side} {self.quantity} {self.symbol} @ ${self.price:.2f}>'


class DailyTradeCount(db.Model):
    """Track daily trade count for risk management."""
    __tablename__ = 'daily_trade_count'
    
    id = db.Column(db.Integer, primary_key=True)
    trade_date = db.Column(db.Date, default=datetime.utcnow().date, nullable=False, unique=True, index=True)
    trade_count = db.Column(db.Integer, default=0, nullable=False)
    
    @staticmethod
    def increment_today():
        """Increment today's trade count."""
        today = datetime.utcnow().date()
        record = DailyTradeCount.query.filter_by(trade_date=today).first()
        if not record:
            record = DailyTradeCount(trade_date=today, trade_count=1)
            db.session.add(record)
        else:
            record.trade_count += 1
        db.session.commit()
        return record.trade_count
    
    @staticmethod
    def get_today_count():
        """Get today's trade count."""
        today = datetime.utcnow().date()
        record = DailyTradeCount.query.filter_by(trade_date=today).first()
        return record.trade_count if record else 0
