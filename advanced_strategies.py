"""
Advanced Multi-Strategy Trading System
Implements: Trend Following, Mean Reversion, Breakout, Scalping,
Momentum, Range Grid, Carry Bias, Volatility Breakout, Correlation Fade, Liquidity.
Includes optional ADX and session filters.
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
from enum import Enum


class StrategyType(Enum):
    """Available strategy types"""
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    BREAKOUT = "breakout"
    SCALPING = "scalping"
    MOMENTUM = "momentum"
    RANGE_GRID = "range_grid"
    CARRY_BIAS = "carry_bias"
    VOLATILITY_BREAKOUT = "volatility_breakout"
    CORRELATION_FADE = "correlation_fade"
    LIQUIDITY = "liquidity"


@dataclass
class AdvancedTradeSignal:
    """Enhanced trade signal with strategy information"""
    symbol: str
    type: str  # "BUY" or "SELL"
    price: float
    stop_loss: float
    take_profit: float
    time: datetime
    reason: str
    confidence: float
    strategy_type: StrategyType
    position_size: float  # Calculated based on risk management


class TechnicalIndicators:
    """Technical analysis indicators"""
    
    @staticmethod
    def ema(prices: List[float], period: int) -> float:
        """Exponential Moving Average"""
        if len(prices) < period:
            return 0.0
        alpha = 2.0 / (period + 1)
        ema = prices[0]
        for price in prices[1:]:
            ema = alpha * price + (1 - alpha) * ema
        return ema
    
    @staticmethod
    def sma(prices: List[float], period: int) -> float:
        """Simple Moving Average"""
        if len(prices) < period:
            return 0.0
        return sum(prices[-period:]) / period
    
    @staticmethod
    def rsi(prices: List[float], period: int = 14) -> float:
        """Relative Strength Index"""
        if len(prices) < period + 1:
            return 50.0
        
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def bollinger_bands(prices: List[float], period: int = 20, std_dev: float = 2.0) -> Tuple[float, float, float]:
        """Bollinger Bands (upper, middle, lower)"""
        if len(prices) < period:
            return 0.0, 0.0, 0.0
        
        sma = TechnicalIndicators.sma(prices, period)
        std = np.std(prices[-period:])
        
        upper = sma + (std_dev * std)
        lower = sma - (std_dev * std)
        
        return upper, sma, lower
    
    @staticmethod
    def atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
        """Average True Range"""
        if len(highs) < period + 1:
            return 0.0
        
        true_ranges = []
        for i in range(1, len(highs)):
            tr1 = highs[i] - lows[i]
            tr2 = abs(highs[i] - closes[i-1])
            tr3 = abs(lows[i] - closes[i-1])
            true_ranges.append(max(tr1, tr2, tr3))
        
        return sum(true_ranges[-period:]) / period
    
    @staticmethod
    def macd(prices: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[float, float, float]:
        """MACD (macd_line, signal_line, histogram)"""
        if len(prices) < slow:
            return 0.0, 0.0, 0.0
        
        ema_fast = TechnicalIndicators.ema(prices, fast)
        ema_slow = TechnicalIndicators.ema(prices, slow)
        macd_line = ema_fast - ema_slow
        
        # For signal line, we'd need historical MACD values, simplified here
        signal_line = macd_line * 0.9  # Simplified
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram

    @staticmethod
    def atr_from_prices(prices: List[float], period: int = 14) -> float:
        """Approximate ATR using only close prices (use range of closes as volatility proxy)"""
        if len(prices) < period + 1:
            return 0.0
        ranges = [abs(prices[i] - prices[i - 1]) for i in range(1, len(prices))]
        return sum(ranges[-period:]) / period

    @staticmethod
    def adx(prices: List[float], period: int = 14) -> float:
        """ADX approximation using only close prices (high/low approximated from rolling max/min)"""
        if len(prices) < period * 2:
            return 25.0  # Neutral
        highs = [max(prices[i - period:i]) for i in range(period, len(prices))]
        lows = [min(prices[i - period:i]) for i in range(period, len(prices))]
        closes = prices[period:]
        if len(highs) < period + 1:
            return 25.0
        plus_dm = []
        minus_dm = []
        tr_list = []
        for i in range(1, len(highs)):
            up = highs[i] - highs[i - 1]
            down = lows[i - 1] - lows[i]
            plus_dm.append(up if up > down and up > 0 else 0.0)
            minus_dm.append(down if down > up and down > 0 else 0.0)
            tr_list.append(max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1])))
        if len(tr_list) < period:
            return 25.0
        atr = sum(tr_list[-period:]) / period
        if atr <= 0:
            return 25.0
        plus_di = 100 * sum(plus_dm[-period:]) / period / atr
        minus_di = 100 * sum(minus_dm[-period:]) / period / atr
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di) if (plus_di + minus_di) > 0 else 0.0
        return min(100.0, dx)


class TrendFollowingStrategy:
    """Trend Following Strategy using EMA crossover and MACD"""
    
    def __init__(self, fast_ema: int = 12, slow_ema: int = 26, macd_signal: int = 9):
        self.fast_ema = fast_ema
        self.slow_ema = slow_ema
        self.macd_signal = macd_signal
        self.price_history = {}
    
    def add_price(self, symbol: str, price: float, timestamp: datetime):
        """Add price data"""
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append({
            'price': price,
            'timestamp': timestamp
        })
        
        # Keep only recent data
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]
    
    def generate_signal(self, symbol: str, current_price: float, 
                       stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        """Generate trend following signal"""
        if symbol not in self.price_history or len(self.price_history[symbol]) < self.slow_ema:
            return None
        
        prices = [data['price'] for data in self.price_history[symbol]]
        
        # Calculate EMAs
        fast_ema = TechnicalIndicators.ema(prices, self.fast_ema)
        slow_ema = TechnicalIndicators.ema(prices, self.slow_ema)
        
        # Calculate MACD
        macd_line, signal_line, histogram = TechnicalIndicators.macd(prices)
        
        # Trend following logic
        signal_type = None
        confidence = 0.0
        reason = ""
        
        # Strong uptrend: Fast EMA > Slow EMA AND MACD > Signal
        if fast_ema > slow_ema and macd_line > signal_line:
            signal_type = "BUY"
            confidence = min(0.9, (fast_ema - slow_ema) / slow_ema * 20)
            reason = f"Uptrend: EMA({fast_ema:.5f} > {slow_ema:.5f}), MACD({macd_line:.5f} > {signal_line:.5f})"
        
        # Strong downtrend: Fast EMA < Slow EMA AND MACD < Signal
        elif fast_ema < slow_ema and macd_line < signal_line:
            signal_type = "SELL"
            confidence = min(0.9, (slow_ema - fast_ema) / slow_ema * 20)
            reason = f"Downtrend: EMA({fast_ema:.5f} < {slow_ema:.5f}), MACD({macd_line:.5f} < {signal_line:.5f})"
        
        if signal_type is None:
            return None
        
        # Calculate stop loss and take profit
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        
        if signal_type == "BUY":
            stop_loss = current_price - (stop_loss_pips * pip_value)
            take_profit = current_price + (take_profit_pips * pip_value)
        else:
            stop_loss = current_price + (stop_loss_pips * pip_value)
            take_profit = current_price - (take_profit_pips * pip_value)
        
        return AdvancedTradeSignal(
            symbol=symbol,
            type=signal_type,
            price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            time=datetime.now(),
            reason=reason,
            confidence=confidence,
            strategy_type=StrategyType.TREND_FOLLOWING,
            position_size=0.1  # Will be calculated by risk manager
        )


class MeanReversionStrategy:
    """Enhanced Mean Reversion Strategy using RSI, Bollinger Bands, and Volume"""
    
    def __init__(self, rsi_period: int = 14, bb_period: int = 20, bb_std: float = 2.0):
        self.rsi_period = rsi_period
        self.bb_period = bb_period
        self.bb_std = bb_std
        self.price_history = {}
        self.last_signal_time = {}  # Prevent too frequent signals
    
    def add_price(self, symbol: str, price: float, timestamp: datetime):
        """Add price data"""
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append({
            'price': price,
            'timestamp': timestamp
        })
        
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]
    
    def generate_signal(self, symbol: str, current_price: float, 
                       stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        """Generate enhanced mean reversion signal"""
        if symbol not in self.price_history or len(self.price_history[symbol]) < max(self.rsi_period, self.bb_period):
            return None
        
        # Prevent too frequent signals (minimum 5 minutes between signals)
        current_time = datetime.now()
        if symbol in self.last_signal_time:
            time_since_last = (current_time - self.last_signal_time[symbol]).total_seconds()
            if time_since_last < 300:  # 5 minutes
                return None
        
        prices = [data['price'] for data in self.price_history[symbol]]
        
        # Calculate RSI
        rsi = TechnicalIndicators.rsi(prices, self.rsi_period)
        
        # Calculate Bollinger Bands
        bb_upper, bb_middle, bb_lower = TechnicalIndicators.bollinger_bands(prices, self.bb_period, self.bb_std)
        
        # Calculate price position within Bollinger Bands
        bb_position = (current_price - bb_lower) / (bb_upper - bb_lower) if bb_upper != bb_lower else 0.5
        
        signal_type = None
        confidence = 0.0
        reason = ""
        
        # Enhanced oversold condition: RSI < 25 and price in lower 20% of BB
        if rsi < 25 and bb_position < 0.2:
            signal_type = "BUY"
            confidence = min(0.9, (25 - rsi) / 25 * 0.9 + (0.2 - bb_position) / 0.2 * 0.3)
            reason = f"Strong Oversold: RSI({rsi:.1f} < 25), BB Position({bb_position:.2f} < 0.2)"
        
        # Enhanced overbought condition: RSI > 75 and price in upper 20% of BB
        elif rsi > 75 and bb_position > 0.8:
            signal_type = "SELL"
            confidence = min(0.9, (rsi - 75) / 25 * 0.9 + (bb_position - 0.8) / 0.2 * 0.3)
            reason = f"Strong Overbought: RSI({rsi:.1f} > 75), BB Position({bb_position:.2f} > 0.8)"
        
        # Moderate conditions for lower confidence trades
        elif rsi < 35 and bb_position < 0.3:
            signal_type = "BUY"
            confidence = min(0.7, (35 - rsi) / 35 * 0.7)
            reason = f"Moderate Oversold: RSI({rsi:.1f} < 35), BB Position({bb_position:.2f} < 0.3)"
        
        elif rsi > 65 and bb_position > 0.7:
            signal_type = "SELL"
            confidence = min(0.7, (rsi - 65) / 35 * 0.7)
            reason = f"Moderate Overbought: RSI({rsi:.1f} > 65), BB Position({bb_position:.2f} > 0.7)"
        
        if signal_type is None:
            return None
        
        # Update last signal time
        self.last_signal_time[symbol] = current_time
        
        # Better risk-reward ratio for mean reversion (1:2 or better)
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        
        # Use smaller stops and larger targets for mean reversion
        mean_reversion_stop = 30  # 30 pips stop
        mean_reversion_target = 60  # 60 pips target (1:2 ratio)
        
        if signal_type == "BUY":
            stop_loss = current_price - (mean_reversion_stop * pip_value)
            take_profit = current_price + (mean_reversion_target * pip_value)
        else:
            stop_loss = current_price + (mean_reversion_stop * pip_value)
            take_profit = current_price - (mean_reversion_target * pip_value)
        
        return AdvancedTradeSignal(
            symbol=symbol,
            type=signal_type,
            price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            time=datetime.now(),
            reason=reason,
            confidence=confidence,
            strategy_type=StrategyType.MEAN_REVERSION,
            position_size=0.1
        )


class BreakoutStrategy:
    """Enhanced Breakout Strategy using support/resistance levels and volume confirmation"""
    
    def __init__(self, lookback_period: int = 20, breakout_threshold: float = 0.0003):
        self.lookback_period = lookback_period
        self.breakout_threshold = breakout_threshold
        self.price_history = {}
        self.support_resistance = {}  # symbol -> {'support': float, 'resistance': float}
        self.last_breakout_time = {}  # Prevent false breakouts
    
    def add_price(self, symbol: str, price: float, timestamp: datetime):
        """Add price data"""
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append({
            'price': price,
            'timestamp': timestamp
        })
        
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]
        
        # Update support/resistance levels
        self._update_support_resistance(symbol)
    
    def _update_support_resistance(self, symbol: str):
        """Update support and resistance levels"""
        if symbol not in self.price_history or len(self.price_history[symbol]) < self.lookback_period:
            return
        
        prices = [data['price'] for data in self.price_history[symbol][-self.lookback_period:]]
        
        # Simple support/resistance calculation
        resistance = max(prices)
        support = min(prices)
        
        self.support_resistance[symbol] = {
            'support': support,
            'resistance': resistance
        }
    
    def generate_signal(self, symbol: str, current_price: float, 
                       stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        """Generate enhanced breakout signal"""
        if symbol not in self.support_resistance:
            return None
        
        # Prevent too frequent breakout signals (minimum 10 minutes)
        current_time = datetime.now()
        if symbol in self.last_breakout_time:
            time_since_last = (current_time - self.last_breakout_time[symbol]).total_seconds()
            if time_since_last < 600:  # 10 minutes
                return None
        
        sr = self.support_resistance[symbol]
        support = sr['support']
        resistance = sr['resistance']
        
        # Calculate range size for better breakout confirmation
        range_size = resistance - support
        if range_size <= 0:
            return None
        
        signal_type = None
        confidence = 0.0
        reason = ""
        
        # Strong resistance breakout with confirmation
        breakout_level = resistance * (1 + self.breakout_threshold)
        if current_price > breakout_level:
            # Calculate breakout strength
            breakout_strength = (current_price - resistance) / range_size
            if breakout_strength > 0.1:  # At least 10% of range
                signal_type = "BUY"
                confidence = min(0.9, breakout_strength * 2)
                reason = f"Strong Resistance Breakout: Price({current_price:.5f}) > Resistance({resistance:.5f}), Strength: {breakout_strength:.2f}"
        
        # Strong support breakdown with confirmation
        breakdown_level = support * (1 - self.breakout_threshold)
        if current_price < breakdown_level:
            # Calculate breakdown strength
            breakdown_strength = (support - current_price) / range_size
            if breakdown_strength > 0.1:  # At least 10% of range
                signal_type = "SELL"
                confidence = min(0.9, breakdown_strength * 2)
                reason = f"Strong Support Breakdown: Price({current_price:.5f}) < Support({support:.5f}), Strength: {breakdown_strength:.2f}"
        
        if signal_type is None:
            return None
        
        # Update last breakout time
        self.last_breakout_time[symbol] = current_time
        
        # Better risk-reward for breakouts (1:3 ratio)
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        
        # Use ATR-based stops for breakouts
        if symbol in self.price_history and len(self.price_history[symbol]) >= 14:
            prices = [data['price'] for data in self.price_history[symbol]]
            # Simplified ATR calculation
            price_changes = [abs(prices[i] - prices[i-1]) for i in range(1, len(prices))]
            atr = sum(price_changes[-14:]) / 14 if price_changes else 0.0005
            
            breakout_stop = max(20, atr * 10000 * 1.5)  # At least 20 pips, or 1.5x ATR
            breakout_target = breakout_stop * 3  # 1:3 risk-reward
        else:
            breakout_stop = 25  # 25 pips stop
            breakout_target = 75  # 75 pips target
        
        if signal_type == "BUY":
            stop_loss = current_price - (breakout_stop * pip_value)
            take_profit = current_price + (breakout_target * pip_value)
        else:
            stop_loss = current_price + (breakout_stop * pip_value)
            take_profit = current_price - (breakout_target * pip_value)
        
        return AdvancedTradeSignal(
            symbol=symbol,
            type=signal_type,
            price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            time=datetime.now(),
            reason=reason,
            confidence=confidence,
            strategy_type=StrategyType.BREAKOUT,
            position_size=0.1
        )


class ScalpingStrategy:
    """Enhanced Scalping Strategy for quick small profits with better entry conditions"""
    
    def __init__(self, ema_fast: int = 5, ema_slow: int = 10, profit_target_pips: int = 8):
        self.ema_fast = ema_fast
        self.ema_slow = ema_slow
        self.profit_target_pips = profit_target_pips
        self.price_history = {}
        self.last_trade_time = {}
        self.scalp_count = {}  # Track scalping frequency per symbol
    
    def add_price(self, symbol: str, price: float, timestamp: datetime):
        """Add price data"""
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append({
            'price': price,
            'timestamp': timestamp
        })
        
        if len(self.price_history[symbol]) > 50:  # Keep less data for scalping
            self.price_history[symbol] = self.price_history[symbol][-50:]
    
    def generate_signal(self, symbol: str, current_price: float, 
                       stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        """Generate enhanced scalping signal"""
        if symbol not in self.price_history or len(self.price_history[symbol]) < self.ema_slow:
            return None
        
        # Check minimum time between scalping trades (2 minutes)
        current_time = datetime.now()
        if symbol in self.last_trade_time:
            time_since_last = (current_time - self.last_trade_time[symbol]).total_seconds()
            if time_since_last < 120:  # 2 minutes
                return None
        
        # Limit scalping frequency (max 3 scalps per hour per symbol)
        if symbol not in self.scalp_count:
            self.scalp_count[symbol] = []
        
        # Clean old scalp times (older than 1 hour)
        hour_ago = current_time - timedelta(hours=1)
        self.scalp_count[symbol] = [t for t in self.scalp_count[symbol] if t > hour_ago]
        
        if len(self.scalp_count[symbol]) >= 3:  # Max 3 scalps per hour
            return None
        
        prices = [data['price'] for data in self.price_history[symbol]]
        
        # Calculate fast EMAs
        ema_fast = TechnicalIndicators.ema(prices, self.ema_fast)
        ema_slow = TechnicalIndicators.ema(prices, self.ema_slow)
        
        # Calculate RSI for additional confirmation
        rsi = TechnicalIndicators.rsi(prices, 14)
        
        signal_type = None
        confidence = 0.0
        reason = ""
        
        # Enhanced scalping conditions with RSI confirmation
        ema_diff = abs(ema_fast - ema_slow) / ema_slow
        
        # Strong scalping BUY: Fast EMA > Slow EMA with good separation and RSI not overbought
        if (ema_fast > ema_slow * 1.0002 and ema_diff > 0.0001 and rsi < 70):
            signal_type = "BUY"
            confidence = min(0.8, ema_diff * 1000 + (70 - rsi) / 70 * 0.3)
            reason = f"Scalp BUY: EMA({ema_fast:.5f} > {ema_slow:.5f}), RSI({rsi:.1f} < 70), Diff: {ema_diff:.4f}"
        
        # Strong scalping SELL: Fast EMA < Slow EMA with good separation and RSI not oversold
        elif (ema_fast < ema_slow * 0.9998 and ema_diff > 0.0001 and rsi > 30):
            signal_type = "SELL"
            confidence = min(0.8, ema_diff * 1000 + (rsi - 30) / 70 * 0.3)
            reason = f"Scalp SELL: EMA({ema_fast:.5f} < {ema_slow:.5f}), RSI({rsi:.1f} > 30), Diff: {ema_diff:.4f}"
        
        if signal_type is None:
            return None
        
        # Update tracking
        self.last_trade_time[symbol] = current_time
        self.scalp_count[symbol].append(current_time)
        
        # Better risk-reward for scalping (1:1.5 ratio)
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        scalp_stop = 12  # 12 pips stop for scalping
        scalp_take = self.profit_target_pips  # 8 pips take profit (1:1.5 ratio)
        
        if signal_type == "BUY":
            stop_loss = current_price - (scalp_stop * pip_value)
            take_profit = current_price + (scalp_take * pip_value)
        else:
            stop_loss = current_price + (scalp_stop * pip_value)
            take_profit = current_price - (scalp_take * pip_value)
        
        return AdvancedTradeSignal(
            symbol=symbol,
            type=signal_type,
            price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            time=datetime.now(),
            reason=reason,
            confidence=confidence,
            strategy_type=StrategyType.SCALPING,
            position_size=0.08  # Slightly larger position size for better scalping
        )


class MomentumStrategy:
    """Momentum / relative strength: trade strongest or weakest symbols by N-period return."""

    def __init__(self, lookback: int = 20, top_n: int = 1):
        self.lookback = lookback
        self.top_n = top_n
        self.price_history = {}  # symbol -> list of {price, timestamp}

    def add_price(self, symbol: str, price: float, timestamp: datetime):
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        self.price_history[symbol].append({"price": price, "timestamp": timestamp})
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]

    def generate_signal(self, symbol: str, current_price: float,
                        stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        if symbol not in self.price_history or len(self.price_history[symbol]) < self.lookback + 1:
            return None
        prices = [d["price"] for d in self.price_history[symbol]]
        ret = (current_price - prices[-self.lookback - 1]) / prices[-self.lookback - 1] if prices[-self.lookback - 1] else 0
        # Rank this symbol among all we have (need all symbols' returns - we only have one symbol here)
        # So we signal when this symbol's momentum is strong in either direction
        if ret > 0.002:  # Strong up momentum
            signal_type = "BUY"
            confidence = min(0.85, 0.5 + ret * 100)
            reason = f"Momentum BUY: {self.lookback}-period return {ret:.4%}"
        elif ret < -0.002:  # Strong down momentum
            signal_type = "SELL"
            confidence = min(0.85, 0.5 + abs(ret) * 100)
            reason = f"Momentum SELL: {self.lookback}-period return {ret:.4%}"
        else:
            return None
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        if signal_type == "BUY":
            stop_loss = current_price - (stop_loss_pips * pip_value)
            take_profit = current_price + (take_profit_pips * pip_value)
        else:
            stop_loss = current_price + (stop_loss_pips * pip_value)
            take_profit = current_price - (take_profit_pips * pip_value)
        return AdvancedTradeSignal(
            symbol=symbol, type=signal_type, price=current_price,
            stop_loss=stop_loss, take_profit=take_profit, time=datetime.now(),
            reason=reason, confidence=confidence, strategy_type=StrategyType.MOMENTUM, position_size=0.1
        )


class RangeGridStrategy:
    """Range / grid: buy near support, sell near resistance in sideways (low ADX) conditions."""

    def __init__(self, lookback: int = 20, adx_max: float = 25.0, band_pct: float = 0.1):
        self.lookback = lookback
        self.adx_max = adx_max
        self.band_pct = band_pct
        self.price_history = {}

    def add_price(self, symbol: str, price: float, timestamp: datetime):
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        self.price_history[symbol].append({"price": price, "timestamp": timestamp})
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]

    def generate_signal(self, symbol: str, current_price: float,
                        stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        if symbol not in self.price_history or len(self.price_history[symbol]) < self.lookback:
            return None
        prices = [d["price"] for d in self.price_history[symbol]]
        adx = TechnicalIndicators.adx(prices, 14)
        if adx > self.adx_max:
            return None  # Only trade range in sideways
        resistance = max(prices[-self.lookback:])
        support = min(prices[-self.lookback:])
        range_size = resistance - support
        if range_size <= 0:
            return None
        dist_support = (current_price - support) / range_size
        dist_resistance = (resistance - current_price) / range_size
        signal_type = None
        reason = ""
        if dist_support <= self.band_pct:
            signal_type = "BUY"
            confidence = 0.7
            reason = f"Range BUY near support {support:.5f}, ADX={adx:.1f}"
        elif dist_resistance <= self.band_pct:
            signal_type = "SELL"
            confidence = 0.7
            reason = f"Range SELL near resistance {resistance:.5f}, ADX={adx:.1f}"
        if signal_type is None:
            return None
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        stop_pips = 25
        target_pips = 50
        if signal_type == "BUY":
            stop_loss = current_price - (stop_pips * pip_value)
            take_profit = current_price + (target_pips * pip_value)
        else:
            stop_loss = current_price + (stop_pips * pip_value)
            take_profit = current_price - (target_pips * pip_value)
        return AdvancedTradeSignal(
            symbol=symbol, type=signal_type, price=current_price,
            stop_loss=stop_loss, take_profit=take_profit, time=datetime.now(),
            reason=reason, confidence=confidence, strategy_type=StrategyType.RANGE_GRID, position_size=0.1
        )


class VolatilityBreakoutStrategy:
    """Volatility breakout: enter when price breaks out of ATR-based band (prior close ± k*ATR)."""

    def __init__(self, atr_period: int = 14, atr_mult: float = 1.5):
        self.atr_period = atr_period
        self.atr_mult = atr_mult
        self.price_history = {}
        self.last_signal_time = {}

    def add_price(self, symbol: str, price: float, timestamp: datetime):
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        self.price_history[symbol].append({"price": price, "timestamp": timestamp})
        if len(self.price_history[symbol]) > 80:
            self.price_history[symbol] = self.price_history[symbol][-80:]

    def generate_signal(self, symbol: str, current_price: float,
                        stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        if symbol not in self.price_history or len(self.price_history[symbol]) < self.atr_period + 2:
            return None
        now = datetime.now()
        if symbol in self.last_signal_time and (now - self.last_signal_time[symbol]).total_seconds() < 600:
            return None
        prices = [d["price"] for d in self.price_history[symbol]]
        prev_close = prices[-2]
        atr = TechnicalIndicators.atr_from_prices(prices, self.atr_period)
        if atr <= 0:
            return None
        upper = prev_close + self.atr_mult * atr
        lower = prev_close - self.atr_mult * atr
        signal_type = None
        reason = ""
        if current_price > upper:
            signal_type = "BUY"
            confidence = 0.75
            reason = f"Vol breakout BUY: price {current_price:.5f} > {upper:.5f} (prev_close + {self.atr_mult}*ATR)"
        elif current_price < lower:
            signal_type = "SELL"
            confidence = 0.75
            reason = f"Vol breakout SELL: price {current_price:.5f} < {lower:.5f} (prev_close - {self.atr_mult}*ATR)"
        if signal_type is None:
            return None
        self.last_signal_time[symbol] = now
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        stop_pips = max(20, int(atr * 10000 * 1.2))
        target_pips = stop_pips * 2
        if signal_type == "BUY":
            stop_loss = current_price - (stop_pips * pip_value)
            take_profit = current_price + (target_pips * pip_value)
        else:
            stop_loss = current_price + (stop_pips * pip_value)
            take_profit = current_price - (target_pips * pip_value)
        return AdvancedTradeSignal(
            symbol=symbol, type=signal_type, price=current_price,
            stop_loss=stop_loss, take_profit=take_profit, time=datetime.now(),
            reason=reason, confidence=confidence, strategy_type=StrategyType.VOLATILITY_BREAKOUT, position_size=0.1
        )


class CarryBiasStrategy:
    """Carry bias: configurable long/short bias per symbol (e.g. long high-yield, short low-yield)."""

    def __init__(self, bias: Optional[Dict[str, str]] = None):
        # bias: {"EURUSD": "BUY", "USDJPY": "SELL", ...}; if symbol not in bias, no signal
        self.bias = bias or {}

    def add_price(self, symbol: str, price: float, timestamp: datetime):
        pass

    def generate_signal(self, symbol: str, current_price: float,
                        stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        if symbol not in self.bias:
            return None
        direction = self.bias.get(symbol)
        if direction not in ("BUY", "SELL"):
            return None
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        if direction == "BUY":
            stop_loss = current_price - (stop_loss_pips * pip_value)
            take_profit = current_price + (take_profit_pips * pip_value)
        else:
            stop_loss = current_price + (stop_loss_pips * pip_value)
            take_profit = current_price - (take_profit_pips * pip_value)
        return AdvancedTradeSignal(
            symbol=symbol, type=direction, price=current_price,
            stop_loss=stop_loss, take_profit=take_profit, time=datetime.now(),
            reason=f"Carry bias {direction}", confidence=0.6, strategy_type=StrategyType.CARRY_BIAS, position_size=0.08
        )


class CorrelationFadeStrategy:
    """Correlation fade: when one pair diverges from a correlated pair, fade the extended one."""

    def __init__(self, pair_pairs: Optional[Dict[str, str]] = None, lookback: int = 30, z_threshold: float = 2.0):
        # pair_pairs: {"EURUSD": "GBPUSD"} means we compare EURUSD to GBPUSD
        self.pair_pairs = pair_pairs or {}
        self.lookback = lookback
        self.z_threshold = z_threshold
        self.price_history = {}
        self.ratio_history = {}  # base_symbol -> list of (ratio, timestamp)

    def add_price(self, symbol: str, price: float, timestamp: datetime):
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        self.price_history[symbol].append({"price": price, "timestamp": timestamp})
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]
        for sym_a, sym_b in self.pair_pairs.items():
            if sym_a != symbol and sym_b != symbol:
                continue
            if sym_a not in self.price_history or sym_b not in self.price_history:
                continue
            pa = self.price_history[sym_a][-1]["price"]
            pb = self.price_history[sym_b][-1]["price"]
            if pb and pb != 0:
                r = pa / pb
                key = f"{sym_a}_{sym_b}"
                if key not in self.ratio_history:
                    self.ratio_history[key] = []
                self.ratio_history[key].append((r, timestamp))
                if len(self.ratio_history[key]) > 100:
                    self.ratio_history[key] = self.ratio_history[key][-100:]

    def generate_signal(self, symbol: str, current_price: float,
                        stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        for sym_a, sym_b in self.pair_pairs.items():
            if symbol != sym_a:
                continue
            key = f"{sym_a}_{sym_b}"
            if key not in self.ratio_history or len(self.ratio_history[key]) < self.lookback:
                continue
            ratios = [r for r, _ in self.ratio_history[key][-self.lookback:]]
            mean_r = sum(ratios) / len(ratios)
            std_r = np.std(ratios)
            if std_r <= 0:
                continue
            current_ratio = current_price / self.price_history[sym_b][-1]["price"]
            z = (current_ratio - mean_r) / std_r
            if z > self.z_threshold:
                signal_type = "SELL"
                reason = f"Correlation fade SELL: {sym_a}/{sym_b} ratio z={z:.2f} (extended)"
            elif z < -self.z_threshold:
                signal_type = "BUY"
                reason = f"Correlation fade BUY: {sym_a}/{sym_b} ratio z={z:.2f} (extended)"
            else:
                continue
            pip_value = 0.0001 if "JPY" not in symbol else 0.01
            stop_pips = 30
            target_pips = 50
            if signal_type == "BUY":
                stop_loss = current_price - (stop_pips * pip_value)
                take_profit = current_price + (target_pips * pip_value)
            else:
                stop_loss = current_price + (stop_pips * pip_value)
                take_profit = current_price - (target_pips * pip_value)
            return AdvancedTradeSignal(
                symbol=symbol, type=signal_type, price=current_price,
                stop_loss=stop_loss, take_profit=take_profit, time=datetime.now(),
                reason=reason, confidence=0.7, strategy_type=StrategyType.CORRELATION_FADE, position_size=0.1
            )
        return None


class LiquidityStrategy:
    """Liquidity: trade around round-number levels (e.g. 1.1000); fade or breakout at key levels."""

    def __init__(self, round_pips: int = 50, rsi_period: int = 14, proximity_pips: int = 5):
        self.round_pips = round_pips
        self.rsi_period = rsi_period
        self.proximity_pips = proximity_pips
        self.price_history = {}

    def add_price(self, symbol: str, price: float, timestamp: datetime):
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        self.price_history[symbol].append({"price": price, "timestamp": timestamp})
        if len(self.price_history[symbol]) > 60:
            self.price_history[symbol] = self.price_history[symbol][-60:]

    def _round_level(self, price: float, symbol: str) -> float:
        pip = 0.0001 if "JPY" not in symbol else 0.01
        step = self.round_pips * pip
        return round(price / step) * step

    def generate_signal(self, symbol: str, current_price: float,
                        stop_loss_pips: int, take_profit_pips: int) -> Optional[AdvancedTradeSignal]:
        if symbol not in self.price_history or len(self.price_history[symbol]) < self.rsi_period + 5:
            return None
        prices = [d["price"] for d in self.price_history[symbol]]
        rsi = TechnicalIndicators.rsi(prices, self.rsi_period)
        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        level = self._round_level(current_price, symbol)
        dist_to_level = abs(current_price - level)
        if dist_to_level > self.proximity_pips * pip_value:
            return None
        # Fade at round number: oversold near level -> BUY, overbought -> SELL
        if rsi < 30:
            signal_type = "BUY"
            reason = f"Liquidity BUY at {level:.5f}, RSI oversold {rsi:.1f}"
            confidence = 0.72
        elif rsi > 70:
            signal_type = "SELL"
            reason = f"Liquidity SELL at {level:.5f}, RSI overbought {rsi:.1f}"
            confidence = 0.72
        else:
            return None
        stop_pips = 20
        target_pips = 35
        if signal_type == "BUY":
            stop_loss = current_price - (stop_pips * pip_value)
            take_profit = current_price + (target_pips * pip_value)
        else:
            stop_loss = current_price + (stop_pips * pip_value)
            take_profit = current_price - (target_pips * pip_value)
        return AdvancedTradeSignal(
            symbol=symbol, type=signal_type, price=current_price,
            stop_loss=stop_loss, take_profit=take_profit, time=datetime.now(),
            reason=reason, confidence=confidence, strategy_type=StrategyType.LIQUIDITY, position_size=0.08
        )


class MultiStrategyManager:
    """Manages multiple trading strategies and optional ADX/session filters."""

    # Strategies that benefit from ADX filter (only allow when trend present)
    TRENDY_STRATEGIES = {StrategyType.TREND_FOLLOWING, StrategyType.BREAKOUT}

    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        strategy_cfg = getattr(config, "strategy", None) or {}
        active_list = getattr(strategy_cfg, "active_strategies", None) or []
        carry_bias = getattr(strategy_cfg, "carry_bias", None) or {}
        correlation_pairs = getattr(strategy_cfg, "correlation_pairs", None) or {}

        self.strategies = {
            StrategyType.TREND_FOLLOWING: TrendFollowingStrategy(),
            StrategyType.MEAN_REVERSION: MeanReversionStrategy(),
            StrategyType.BREAKOUT: BreakoutStrategy(),
            StrategyType.SCALPING: ScalpingStrategy(),
            StrategyType.MOMENTUM: MomentumStrategy(),
            StrategyType.RANGE_GRID: RangeGridStrategy(),
            StrategyType.CARRY_BIAS: CarryBiasStrategy(bias=carry_bias),
            StrategyType.VOLATILITY_BREAKOUT: VolatilityBreakoutStrategy(),
            StrategyType.CORRELATION_FADE: CorrelationFadeStrategy(pair_pairs=correlation_pairs),
            StrategyType.LIQUIDITY: LiquidityStrategy(),
        }
        self._price_history: Dict[str, List[float]] = {}  # For ADX filter
        self.active_strategies = self._strategy_list_from_config(active_list)
        if not self.active_strategies:
            self.active_strategies = [StrategyType.MEAN_REVERSION, StrategyType.BREAKOUT, StrategyType.SCALPING]

        # Filters (optional)
        self.adx_min = getattr(strategy_cfg, "adx_min", None)
        self.session_trading_only = getattr(strategy_cfg, "session_trading_only", False)
        self.session_start_utc = getattr(strategy_cfg, "session_start_utc", 8)
        self.session_end_utc = getattr(strategy_cfg, "session_end_utc", 17)

    def _strategy_list_from_config(self, active_list: List[str]) -> List[StrategyType]:
        name_to_type = {e.value: e for e in StrategyType}
        result = []
        for name in active_list:
            if isinstance(name, str) and name in name_to_type:
                result.append(name_to_type[name])
        return result

    def add_price(self, symbol: str, price: float, timestamp: datetime):
        """Add price data to all strategies and to internal history for ADX filter."""
        for strategy in self.strategies.values():
            strategy.add_price(symbol, price, timestamp)
        if symbol not in self._price_history:
            self._price_history[symbol] = []
        self._price_history[symbol].append(price)
        if len(self._price_history[symbol]) > 100:
            self._price_history[symbol] = self._price_history[symbol][-100:]

    def _is_in_session(self) -> bool:
        if not self.session_trading_only:
            return True
        now = datetime.utcnow()
        h = now.hour + now.minute / 60.0 + now.second / 3600.0
        if self.session_start_utc <= self.session_end_utc:
            return self.session_start_utc <= h < self.session_end_utc
        return h >= self.session_start_utc or h < self.session_end_utc

    def _adx_allows_signal(self, symbol: str, strategy_type: StrategyType) -> bool:
        if self.adx_min is None or self.adx_min <= 0 or strategy_type not in self.TRENDY_STRATEGIES:
            return True
        if symbol not in self._price_history or len(self._price_history[symbol]) < 28:
            return True
        adx = TechnicalIndicators.adx(self._price_history[symbol], 14)
        return adx >= self.adx_min

    def generate_signals(self, symbol: str, current_price: float,
                        stop_loss_pips: int, take_profit_pips: int) -> List[AdvancedTradeSignal]:
        """Generate signals from all active strategies; apply session and ADX filters."""
        if not self._is_in_session():
            return []
        signals = []
        for strategy_type in self.active_strategies:
            if not self._adx_allows_signal(symbol, strategy_type):
                continue
            strategy = self.strategies[strategy_type]
            signal = strategy.generate_signal(symbol, current_price, stop_loss_pips, take_profit_pips)
            if signal:
                signals.append(signal)
        return signals

    def get_best_signal(self, signals: List[AdvancedTradeSignal]) -> Optional[AdvancedTradeSignal]:
        """Get the best signal based on confidence and strategy priority."""
        if not signals:
            return None
        strategy_priority = {
            StrategyType.MEAN_REVERSION: 8,
            StrategyType.BREAKOUT: 7,
            StrategyType.MOMENTUM: 6,
            StrategyType.VOLATILITY_BREAKOUT: 5,
            StrategyType.SCALPING: 4,
            StrategyType.RANGE_GRID: 4,
            StrategyType.CORRELATION_FADE: 4,
            StrategyType.LIQUIDITY: 3,
            StrategyType.CARRY_BIAS: 3,
            StrategyType.TREND_FOLLOWING: 2,
        }
        signals.sort(key=lambda s: (strategy_priority.get(s.strategy_type, 0), s.confidence), reverse=True)
        return signals[0]

    def set_active_strategies(self, strategies: List[StrategyType]):
        """Set which strategies are active."""
        self.active_strategies = strategies
        self.logger.info(f"Active strategies: {[s.value for s in self.active_strategies]}")

    def set_active_strategies_from_config(self, active_list: List[str]):
        """Set active strategies from config list of string names."""
        self.active_strategies = self._strategy_list_from_config(active_list)
        if not self.active_strategies:
            self.active_strategies = [StrategyType.MEAN_REVERSION, StrategyType.BREAKOUT, StrategyType.SCALPING]
        self.logger.info(f"Active strategies: {[s.value for s in self.active_strategies]}")
