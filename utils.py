import logging
import functools
from flask import flash, redirect, url_for, g
from typing import Optional, Dict, Any
import re

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom validation error"""
    pass


def handle_errors(f):
    """Decorator to handle common errors gracefully"""
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ValidationError as e:
            logger.error(f"Validation error in {f.__name__}: {str(e)}")
            flash(str(e), 'error')
            return redirect(url_for('index'))
        except ValueError as e:
            logger.error(f"Value error in {f.__name__}: {str(e)}")
            flash('Invalid input provided. Please check your data and try again.', 'error')
            return redirect(url_for('index'))
        except Exception as e:
            logger.error(f"Unexpected error in {f.__name__}: {str(e)}", exc_info=True)
            flash('An unexpected error occurred. Please try again later.', 'error')
            return redirect(url_for('index'))
    return wrapper


def validate_trading_input(symbol: str, amount: float) -> Dict[str, Any]:
    """
    Validate trading input parameters
    
    Args:
        symbol: Stock symbol to validate
        amount: Investment amount to validate
        
    Returns:
        Dict containing validation results
        
    Raises:
        ValidationError: If validation fails
    """
    errors = []
    
    # Validate symbol
    if not symbol or not isinstance(symbol, str):
        errors.append("Stock symbol is required")
    elif len(symbol) > 10:
        errors.append("Stock symbol too long")
    elif not re.match(r'^[A-Z0-9.]+$', symbol.upper()):
        errors.append("Invalid stock symbol format")
    
    # Validate amount
    if amount is None:
        errors.append("Investment amount is required")
    elif not isinstance(amount, (int, float)):
        errors.append("Investment amount must be a number")
    elif amount <= 0:
        errors.append("Investment amount must be positive")
    elif amount > 1000000:  # $1M limit
        errors.append("Investment amount exceeds maximum limit")
    
    if errors:
        raise ValidationError("; ".join(errors))
    
    return {
        'symbol': symbol.upper(),
        'amount': float(amount)
    }


def validate_user_credentials(api_key: str, secret_key: str, platform: str) -> bool:
    """
    Validate user's trading credentials format
    
    Args:
        api_key: API key to validate
        secret_key: Secret key to validate
        platform: Trading platform ('alpaca', 'ib', etc.)
        
    Returns:
        bool: True if credentials appear valid
    """
    if platform == 'alpaca':
        # Basic Alpaca key format validation
        if api_key and not re.match(r'^[A-Z0-9]{20}$', api_key):
            return False
        if secret_key and len(secret_key) < 40:
            return False
    
    return True


def safe_float_conversion(value: Any, default: float = 0.0) -> float:
    """
    Safely convert a value to float
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
        
    Returns:
        float: Converted value or default
    """
    try:
        return float(value) if value is not None else default
    except (ValueError, TypeError):
        return default


def format_currency(amount: Optional[float]) -> str:
    """
    Format currency with proper formatting
    
    Args:
        amount: Amount to format
        
    Returns:
        str: Formatted currency string
    """
    if amount is None:
        return "N/A"
    
    try:
        return f"${float(amount):,.2f}"
    except (ValueError, TypeError):
        return "N/A"


def sanitize_user_input(input_str: str, max_length: int = 100) -> str:
    """
    Sanitize user input by removing potentially dangerous characters
    
    Args:
        input_str: Input string to sanitize
        max_length: Maximum allowed length
        
    Returns:
        str: Sanitized string
    """
    if not input_str:
        return ""
    
    # Remove potentially dangerous characters
    sanitized = re.sub(r'[<>"\';()&]', '', str(input_str))
    
    # Limit length
    return sanitized[:max_length].strip()


def log_trading_activity(user_email: str, action: str, symbol: str, 
                        quantity: int, price: float, success: bool):
    """
    Log trading activity for audit purposes
    
    Args:
        user_email: User's email
        action: Trading action ('BUY', 'SELL')
        symbol: Stock symbol
        quantity: Number of shares
        price: Price per share
        success: Whether the trade was successful
    """
    status = "SUCCESS" if success else "FAILED"
    total_value = quantity * price
    
    logger.info(
        f"TRADE {status}: User={user_email}, Action={action}, "
        f"Symbol={symbol}, Qty={quantity}, Price=${price:.2f}, "
        f"Total=${total_value:.2f}"
    )


def check_broker_connection(broker) -> bool:
    """
    Check if broker connection is healthy
    
    Args:
        broker: Broker instance to check
        
    Returns:
        bool: True if connection is healthy
    """
    try:
        if not broker:
            return False
            
        if hasattr(broker, 'connected'):
            return broker.connected
            
        # Try to get account info as a health check
        if hasattr(broker, 'get_account_info'):
            account_info = broker.get_account_info()
            return bool(account_info)
            
        return False
    except Exception as e:
        logger.error(f"Error checking broker connection: {str(e)}")
        return False


def rate_limit_check(user_id: int, action: str) -> bool:
    """
    Simple rate limiting check (in production, use Redis or similar)
    
    Args:
        user_id: User ID to check
        action: Action being performed
        
    Returns:
        bool: True if action is allowed
    """
    # This is a placeholder - implement proper rate limiting in production
    # For now, just return True
    return True
