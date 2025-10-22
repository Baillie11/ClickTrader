from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, FloatField, IntegerField, SubmitField
from wtforms.validators import DataRequired, Email, Length, NumberRange, ValidationError
import re


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign In')


class RegistrationForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    display_name = StringField('Display Name', validators=[DataRequired(), Length(min=2, max=80)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    submit = SubmitField('Register')


class StockTradeForm(FlaskForm):
    stock_symbol = SelectField('Stock Symbol', validators=[DataRequired()])
    investment_amount = FloatField('Investment Amount', validators=[
        DataRequired(), 
        NumberRange(min=1, message='Investment amount must be at least $1')
    ])
    submit = SubmitField('Add to Portfolio')


class ProfileForm(FlaskForm):
    trading_platform = SelectField('Trading Platform', choices=[
        ('alpaca', 'Alpaca'),
        ('ib', 'Interactive Brokers'),
        ('moomoo', 'Moomoo')
    ], validators=[DataRequired()])
    
    primary_market = SelectField('Primary Market', choices=[
        ('asx', 'ASX (Australian Securities Exchange)'),
        ('nyse', 'NYSE (New York Stock Exchange)'),
        ('nasdaq', 'NASDAQ')
    ], validators=[DataRequired()])
    
    timezone = SelectField('Timezone', validators=[DataRequired()])
    
    # Alpaca credentials
    alpaca_api_key = StringField('Alpaca API Key')
    alpaca_secret_key = StringField('Alpaca Secret Key')
    
    # Interactive Brokers settings
    ib_host = StringField('IB Host', default='127.0.0.1')
    ib_port = IntegerField('IB Port', default=7497, validators=[
        NumberRange(min=1, max=65535, message='Port must be between 1 and 65535')
    ])
    ib_client_id = IntegerField('IB Client ID', default=1, validators=[
        NumberRange(min=1, message='Client ID must be positive')
    ])
    
    # Moomoo API credentials
    moomoo_api_key = StringField('Moomoo API Key')
    moomoo_secret_key = StringField('Moomoo Secret Key')
    
    submit = SubmitField('Update Profile')
    
    def validate_alpaca_api_key(self, field):
        """Validate Alpaca API key format if provided"""
        if field.data and self.trading_platform.data == 'alpaca':
            if not re.match(r'^[A-Z0-9]{20}$', field.data):
                raise ValidationError('Alpaca API Key should be 20 characters of uppercase letters and numbers')
    
    def validate_alpaca_secret_key(self, field):
        """Validate Alpaca secret key format if provided"""
        if field.data and self.trading_platform.data == 'alpaca':
            if len(field.data) < 40:
                raise ValidationError('Alpaca Secret Key appears to be invalid')
