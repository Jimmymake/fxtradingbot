"""
Advanced Risk Management System
Implements: ATR-based stops, position sizing, drawdown protection, and portfolio management
"""

import numpy as np
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from advanced_strategies import AdvancedTradeSignal, TechnicalIndicators


@dataclass
class RiskMetrics:
    """Risk management metrics"""
    account_balance: float
    account_equity: float
    daily_pnl: float
    max_drawdown: float
    current_drawdown: float
    risk_per_trade: float
    max_risk_per_day: float
    position_count: int
    max_positions: int


class AdvancedRiskManager:
    """Advanced risk management with ATR-based stops and dynamic position sizing"""
    
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        
        # Risk parameters - More conservative for better profitability
        self.max_risk_per_trade = 0.01  # 1% of account per trade (more conservative)
        self.max_risk_per_day = 0.03    # 3% of account per day (more conservative)
        self.max_drawdown = 0.05        # 5% max drawdown (more conservative)
        self.max_positions = 3          # Maximum concurrent positions (fewer positions)
        
        # Tracking
        self.daily_start_balance = None
        self.daily_start_time = None
        self.peak_balance = None
        self.current_positions = {}  # symbol -> position info
        self.daily_trades = []
        self.price_history = {}  # For ATR calculation
        
    def update_account_info(self, account_info: dict):
        """Update account information"""
        self.account_balance = account_info.get('balance', 0.0)
        self.account_equity = account_info.get('equity', self.account_balance)
        
        # Initialize daily tracking
        current_date = datetime.now().date()
        if self.daily_start_time is None or self.daily_start_time.date() != current_date:
            self.daily_start_balance = self.account_balance
            self.daily_start_time = datetime.now()
            self.daily_trades = []
            self.logger.info(f"Daily tracking reset. Start balance: {self.daily_start_balance:.2f}")
        
        # Update peak balance for drawdown calculation
        if self.peak_balance is None or self.account_equity > self.peak_balance:
            self.peak_balance = self.account_equity
    
    def add_price_data(self, symbol: str, price: float, timestamp: datetime):
        """Add price data for ATR calculation"""
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append({
            'price': price,
            'timestamp': timestamp
        })
        
        # Keep only recent data (last 50 prices)
        if len(self.price_history[symbol]) > 50:
            self.price_history[symbol] = self.price_history[symbol][-50:]
    
    def calculate_atr(self, symbol: str, period: int = 14) -> float:
        """Calculate Average True Range for dynamic stop loss"""
        if symbol not in self.price_history or len(self.price_history[symbol]) < period + 1:
            return 0.0
        
        prices = [data['price'] for data in self.price_history[symbol]]
        
        # For simplicity, use price range as ATR approximation
        recent_prices = prices[-period:]
        price_range = max(recent_prices) - min(recent_prices)
        return price_range / period
    
    def calculate_position_size(self, signal: AdvancedTradeSignal, account_balance: float) -> float:
        """Calculate optimal position size based on risk management"""
        # Get ATR for dynamic stop loss
        atr = self.calculate_atr(signal.symbol)
        
        # Calculate risk amount (2% of account)
        risk_amount = account_balance * self.max_risk_per_trade
        
        # Calculate stop distance in pips
        if signal.type == "BUY":
            stop_distance_pips = abs(signal.price - signal.stop_loss)
        else:
            stop_distance_pips = abs(signal.stop_loss - signal.price)
        
        # Convert to pips for major pairs
        pip_value = 0.0001 if "JPY" not in signal.symbol else 0.01
        stop_distance_pips = stop_distance_pips / pip_value
        
        # Ensure minimum stop distance
        if stop_distance_pips < 10:  # Minimum 10 pips
            stop_distance_pips = 10
        
        # Calculate position size based on risk
        # Risk = Position Size * Stop Distance (in pips) * Pip Value
        # Position Size = Risk / (Stop Distance * Pip Value)
        position_size = risk_amount / (stop_distance_pips * pip_value * 100000)  # 100000 for lot size conversion
        
        # Apply strategy-specific adjustments
        if signal.strategy_type.value == "scalping":
            position_size *= 0.6  # Smaller positions for scalping
        elif signal.strategy_type.value == "mean_reversion":
            position_size *= 1.1  # Slightly larger positions for mean reversion (most profitable)
        elif signal.strategy_type.value == "breakout":
            position_size *= 1.0  # Standard positions for breakout
        elif signal.strategy_type.value == "trend_following":
            position_size *= 0.8  # Smaller positions for trend following (often loses)
        
        # Ensure position size is within reasonable limits
        max_position = 0.5  # Max 0.5 lots
        min_position = 0.01  # Min 0.01 lots
        position_size = max(min_position, min(position_size, max_position))
        
        # Round to standard lot sizes
        if position_size < 0.1:
            position_size = 0.01
        elif position_size < 0.2:
            position_size = 0.1
        elif position_size < 0.3:
            position_size = 0.2
        else:
            position_size = round(position_size, 1)
        
        # Log the calculation for debugging
        self.logger.info(f"Position size calculation for {signal.symbol}: "
                        f"Risk: ${risk_amount:.2f}, Stop: {stop_distance_pips:.1f} pips, "
                        f"ATR: {atr:.5f}, Size: {position_size} lots")
        
        return position_size
    
    def can_open_position(self, signal: AdvancedTradeSignal) -> Tuple[bool, str]:
        """Check if we can open a new position"""
        # Check maximum positions
        if len(self.current_positions) >= self.max_positions:
            return False, f"Maximum positions reached ({self.max_positions})"
        
        # Check if position already exists for this symbol
        if signal.symbol in self.current_positions:
            return False, f"Position already exists for {signal.symbol}"
        
        # Check daily risk limit
        daily_risk_used = self.calculate_daily_risk_used()
        if daily_risk_used >= self.max_risk_per_day:
            return False, f"Daily risk limit reached ({daily_risk_used:.2%})"
        
        # Check drawdown
        current_drawdown = self.calculate_current_drawdown()
        if current_drawdown >= self.max_drawdown:
            return False, f"Maximum drawdown reached ({current_drawdown:.2%})"
        
        # Check account balance
        if self.account_balance <= 0:
            return False, "Insufficient account balance"
        
        return True, "Position allowed"
    
    def calculate_daily_risk_used(self) -> float:
        """Calculate daily risk used"""
        if self.daily_start_balance is None or self.daily_start_balance <= 0:
            return 0.0
        
        daily_pnl = self.account_balance - self.daily_start_balance
        return abs(daily_pnl) / self.daily_start_balance
    
    def calculate_current_drawdown(self) -> float:
        """Calculate current drawdown from peak"""
        if self.peak_balance is None or self.peak_balance <= 0:
            return 0.0
        
        return (self.peak_balance - self.account_equity) / self.peak_balance
    
    def add_position(self, signal: AdvancedTradeSignal, position_size: float):
        """Add a new position to tracking"""
        self.current_positions[signal.symbol] = {
            'signal': signal,
            'position_size': position_size,
            'entry_time': datetime.now(),
            'entry_price': signal.price
        }
        
        self.daily_trades.append({
            'symbol': signal.symbol,
            'type': signal.type,
            'size': position_size,
            'price': signal.price,
            'strategy': signal.strategy_type.value,
            'time': datetime.now()
        })
        
        self.logger.info(f"Position added: {signal.type} {signal.symbol} {position_size} lots "
                        f"at {signal.price} (Strategy: {signal.strategy_type.value})")
    
    def remove_position(self, symbol: str, exit_price: float, exit_reason: str = "Closed"):
        """Remove a position from tracking"""
        if symbol not in self.current_positions:
            return
        
        position = self.current_positions[symbol]
        signal = position['signal']
        position_size = position['position_size']
        entry_price = position['entry_price']
        
        # Calculate P&L
        if signal.type == "BUY":
            pnl = (exit_price - entry_price) * position_size * 100000  # Simplified P&L calculation
        else:
            pnl = (entry_price - exit_price) * position_size * 100000
        
        self.logger.info(f"Position closed: {signal.type} {symbol} {position_size} lots "
                        f"Entry: {entry_price}, Exit: {exit_price}, P&L: {pnl:.2f} ({exit_reason})")
        
        del self.current_positions[symbol]
    
    def get_risk_metrics(self) -> RiskMetrics:
        """Get current risk metrics"""
        daily_pnl = 0.0
        if self.daily_start_balance:
            daily_pnl = self.account_balance - self.daily_start_balance
        
        return RiskMetrics(
            account_balance=self.account_balance,
            account_equity=self.account_equity,
            daily_pnl=daily_pnl,
            max_drawdown=self.max_drawdown,
            current_drawdown=self.calculate_current_drawdown(),
            risk_per_trade=self.max_risk_per_trade,
            max_risk_per_day=self.max_risk_per_day,
            position_count=len(self.current_positions),
            max_positions=self.max_positions
        )
    
    def should_stop_trading(self) -> Tuple[bool, str]:
        """Check if trading should be stopped"""
        # Check drawdown
        current_drawdown = self.calculate_current_drawdown()
        if current_drawdown >= self.max_drawdown:
            return True, f"Maximum drawdown reached: {current_drawdown:.2%}"
        
        # Check daily loss
        daily_risk_used = self.calculate_daily_risk_used()
        if daily_risk_used >= self.max_risk_per_day:
            return True, f"Daily risk limit reached: {daily_risk_used:.2%}"
        
        # Check account balance
        if self.account_balance <= 0:
            return True, "Account balance is zero or negative"
        
        return False, "Trading allowed"
    
    def optimize_stop_loss(self, signal: AdvancedTradeSignal) -> AdvancedTradeSignal:
        """Optimize stop loss using ATR with minimum distance requirements"""
        atr = self.calculate_atr(signal.symbol)
        pip_value = 0.0001 if "JPY" not in signal.symbol else 0.01
        
        # Calculate minimum stop distance (20 pips minimum for better entries)
        min_stop_distance = 20 * pip_value
        
        # Calculate ATR-based stop distance
        if atr > 0:
            atr_stop_distance = max(atr * 2, min_stop_distance)
        else:
            atr_stop_distance = min_stop_distance
        
        # Apply stop loss with proper distance
        if signal.type == "BUY":
            # For BUY orders, stop loss should be below entry price
            new_stop_loss = signal.price - atr_stop_distance
        else:
            # For SELL orders, stop loss should be above entry price
            new_stop_loss = signal.price + atr_stop_distance
        
        # Update signal with optimized stop loss
        signal.stop_loss = new_stop_loss
        
        # Calculate take profit (2.5:1 risk-reward ratio for better profitability)
        if signal.type == "BUY":
            signal.take_profit = signal.price + (atr_stop_distance * 2.5)
        else:
            signal.take_profit = signal.price - (atr_stop_distance * 2.5)
        
        # Log the calculation for debugging
        stop_distance_pips = atr_stop_distance / pip_value
        self.logger.info(f"Optimized stop loss for {signal.symbol}: {signal.stop_loss:.5f} "
                        f"(ATR: {atr:.5f}, Distance: {stop_distance_pips:.1f} pips)")
        
        return signal
    
    def get_position_summary(self) -> str:
        """Get summary of current positions"""
        if not self.current_positions:
            return "No open positions"
        
        summary = "Open Positions:\n"
        for symbol, position in self.current_positions.items():
            signal = position['signal']
            size = position['size']
            entry_price = position['entry_price']
            entry_time = position['entry_time']
            
            summary += f"  {symbol}: {signal.type} {size} lots at {entry_price} "
            summary += f"({signal.strategy_type.value}) - {entry_time.strftime('%H:%M:%S')}\n"
        
        return summary.strip()
