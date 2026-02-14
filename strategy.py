"""
Enhanced Trading Strategy with Smart Filters
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional, Dict


@dataclass
class TradeSignal:
    """Trade signal data structure"""
    symbol: str
    type: str  # "BUY" or "SELL"
    price: float
    stop_loss: float
    take_profit: float
    time: datetime
    reason: str
    confidence: float  # Signal confidence (0.0 to 1.0)


class MovingAverageStrategy:
    """Enhanced Moving Average Crossover Strategy with Smart Filters"""
    
    def __init__(self, fast_period: int = 10, slow_period: int = 30, 
                 min_trade_interval: int = 300,  # 5 minutes minimum between trades
                 volatility_threshold: float = 0.001,  # 0.1% minimum volatility
                 trend_confirmation_periods: int = 3):  # 3 periods for trend confirmation
        """Initialize enhanced strategy"""
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.min_trade_interval = min_trade_interval  # seconds
        self.volatility_threshold = volatility_threshold
        self.trend_confirmation_periods = trend_confirmation_periods
        
        self.price_history = {}  # symbol -> list of prices
        self.last_trade_time = {}  # symbol -> last trade timestamp
        self.last_signal_type = {}  # symbol -> last signal type (BUY/SELL)
    
    def add_price(self, symbol: str, price: float, timestamp: datetime):
        """Add price data for a symbol"""
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append({
            'price': price,
            'timestamp': timestamp
        })
        
        # Keep only recent data (last 100 prices)
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]
    
    def calculate_moving_average(self, prices: List[float], period: int) -> float:
        """Calculate simple moving average"""
        if len(prices) < period:
            return 0.0
        return sum(prices[-period:]) / period
    
    def calculate_volatility(self, prices: List[float], period: int = 20) -> float:
        """Calculate price volatility (standard deviation)"""
        if len(prices) < period:
            return 0.0
        recent_prices = prices[-period:]
        return np.std(recent_prices) / np.mean(recent_prices)
    
    def check_trend_confirmation(self, prices: List[float], signal_type: str) -> bool:
        """Check if trend is confirmed over multiple periods"""
        if len(prices) < self.trend_confirmation_periods + self.slow_period:
            return False
        
        # Get recent moving averages for trend confirmation
        recent_ma_values = []
        for i in range(self.trend_confirmation_periods):
            period_prices = prices[-(self.slow_period + i):-i] if i > 0 else prices[-self.slow_period:]
            ma = self.calculate_moving_average(period_prices, self.slow_period)
            recent_ma_values.append(ma)
        
        # Check if trend is consistent
        if signal_type == "BUY":
            # For BUY, check if MA is consistently rising
            return all(recent_ma_values[i] >= recent_ma_values[i+1] for i in range(len(recent_ma_values)-1))
        else:  # SELL
            # For SELL, check if MA is consistently falling
            return all(recent_ma_values[i] <= recent_ma_values[i+1] for i in range(len(recent_ma_values)-1))
    
    def can_trade(self, symbol: str, signal_type: str) -> tuple[bool, str]:
        """Check if trading is allowed based on filters"""
        current_time = datetime.now()
        
        # 1. Check minimum time between trades
        if symbol in self.last_trade_time:
            time_since_last = (current_time - self.last_trade_time[symbol]).total_seconds()
            if time_since_last < self.min_trade_interval:
                return False, f"Too soon since last trade ({time_since_last:.0f}s < {self.min_trade_interval}s)"
        
        # 2. Check for opposite trades (position management)
        if symbol in self.last_signal_type:
            if self.last_signal_type[symbol] == signal_type:
                return False, f"Same signal type as last trade ({signal_type})"
        
        # 3. Check volatility
        if symbol in self.price_history and len(self.price_history[symbol]) >= 20:
            prices = [data['price'] for data in self.price_history[symbol]]
            volatility = self.calculate_volatility(prices)
            if volatility < self.volatility_threshold:
                return False, f"Low volatility ({volatility:.4f} < {self.volatility_threshold})"
        
        return True, "All filters passed"
    
    def generate_signal(self, symbol: str, current_price: float, 
                       stop_loss_pips: int, take_profit_pips: int) -> Optional[TradeSignal]:
        """Generate trading signal for a symbol with smart filters"""
        if symbol not in self.price_history or len(self.price_history[symbol]) < self.slow_period:
            return None
        
        # Get recent prices
        prices = [data['price'] for data in self.price_history[symbol]]
        
        # Calculate moving averages
        fast_ma = self.calculate_moving_average(prices, self.fast_period)
        slow_ma = self.calculate_moving_average(prices, self.slow_period)
        
        if fast_ma == 0 or slow_ma == 0:
            return None
        
        # Calculate previous moving averages for crossover detection
        if len(prices) < self.slow_period + 1:
            return None
        
        prev_fast_ma = self.calculate_moving_average(prices[:-1], self.fast_period)
        prev_slow_ma = self.calculate_moving_average(prices[:-1], self.slow_period)
        
        # Check for crossover
        signal_type = None
        confidence = 0.0
        reason = ""
        
        # Bullish crossover (fast MA crosses above slow MA)
        if (prev_fast_ma <= prev_slow_ma and fast_ma > slow_ma):
            signal_type = "BUY"
            confidence = min(0.8, abs(fast_ma - slow_ma) / slow_ma * 10)
            reason = f"Fast MA ({fast_ma:.5f}) crossed above Slow MA ({slow_ma:.5f})"
        
        # Bearish crossover (fast MA crosses below slow MA)
        elif (prev_fast_ma >= prev_slow_ma and fast_ma < slow_ma):
            signal_type = "SELL"
            confidence = min(0.8, abs(fast_ma - slow_ma) / slow_ma * 10)
            reason = f"Fast MA ({fast_ma:.5f}) crossed below Slow MA ({slow_ma:.5f})"
        
        if signal_type is None:
            return None
        
        # Apply smart filters
        can_trade, filter_reason = self.can_trade(symbol, signal_type)
        if not can_trade:
            return None  # Filter blocked the trade
        
        # Check trend confirmation
        if not self.check_trend_confirmation(prices, signal_type):
            return None  # Trend not confirmed
        
        # Calculate volatility and adjust confidence
        volatility = self.calculate_volatility(prices)
        if volatility > self.volatility_threshold * 2:  # High volatility
            confidence *= 1.2  # Increase confidence for high volatility
        else:
            confidence *= 0.8  # Decrease confidence for low volatility
        
        # Calculate stop loss and take profit
        pip_value = 0.0001  # For most major pairs
        if "JPY" in symbol:
            pip_value = 0.01
        
        if signal_type == "BUY":
            stop_loss = current_price - (stop_loss_pips * pip_value)
            take_profit = current_price + (take_profit_pips * pip_value)
        else:  # SELL
            stop_loss = current_price + (stop_loss_pips * pip_value)
            take_profit = current_price - (take_profit_pips * pip_value)
        
        # Update tracking
        self.last_trade_time[symbol] = datetime.now()
        self.last_signal_type[symbol] = signal_type
        
        # Enhanced reason with filter info
        enhanced_reason = f"{reason} | Volatility: {volatility:.4f} | Filters: {filter_reason}"
        
        return TradeSignal(
            symbol=symbol,
            type=signal_type,
            price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            time=datetime.now(),
            reason=enhanced_reason,
            confidence=min(1.0, confidence)
        )
    
    def get_strategy_info(self) -> dict:
        """Get strategy information"""
        return {
            "name": "Enhanced Moving Average Crossover",
            "fast_period": self.fast_period,
            "slow_period": self.slow_period,
            "min_trade_interval": self.min_trade_interval,
            "volatility_threshold": self.volatility_threshold,
            "trend_confirmation_periods": self.trend_confirmation_periods,
            "description": f"Enhanced MA crossover with smart filters: "
                          f"min {self.min_trade_interval}s between trades, "
                          f"volatility filter ({self.volatility_threshold}), "
                          f"trend confirmation ({self.trend_confirmation_periods} periods), "
                          f"position management"
        }
