"""
Multi-pair trading manager
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from strategy import MovingAverageStrategy, TradeSignal


@dataclass
class PairPerformance:
    """Performance metrics for a trading pair"""
    symbol: str
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    total_profit: float = 0.0
    total_loss: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    score: float = 15.0  # Initial score for new pairs


@dataclass
class TradeResult:
    """Trade result data"""
    symbol: str
    type: str
    entry_price: float
    exit_price: float
    profit: float
    timestamp: datetime


class MultiPairManager:
    """Manages multiple trading pairs and their strategies"""
    
    def __init__(self, config, logger, account):
        """Initialize multi-pair manager"""
        self.config = config
        self.logger = logger
        self.account = account
        
        # Initialize strategies for each symbol
        self.strategies = {}
        self.performance = {}
        self.last_rebalance = datetime.now()
        
        for symbol in config.trading.symbols:
            self.strategies[symbol] = MovingAverageStrategy(
                fast_period=config.strategy.fast_period,
                slow_period=config.strategy.slow_period,
                min_trade_interval=config.strategy.min_trade_interval,
                volatility_threshold=config.strategy.volatility_threshold,
                trend_confirmation_periods=config.strategy.trend_confirmation_periods
            )
            self.performance[symbol] = PairPerformance(symbol=symbol)
        
        # Select initial active pairs
        self.active_pairs = self._select_active_pairs()
        self.logger.info(f"Pair selection updated. Active pairs: {self.active_pairs}")
        self._log_pair_scores()
    
    async def update_price(self, symbol: str, price_data):
        """Update price data for a symbol"""
        try:
            # Extract price from MetaApi price data
            if hasattr(price_data, 'bid') and hasattr(price_data, 'ask'):
                current_price = (price_data.bid + price_data.ask) / 2
            elif hasattr(price_data, 'price'):
                current_price = price_data.price
            else:
                current_price = float(price_data)
            
            # Add price to strategy
            if symbol in self.strategies:
                self.strategies[symbol].add_price(symbol, current_price, datetime.now())
            
        except Exception as e:
            self.logger.error(f"Failed to update price for {symbol}: {e}")
    
    async def get_best_signals(self) -> List[TradeSignal]:
        """Get the best trading signals from active pairs"""
        signals = []
        
        try:
            # Check if we need to rebalance
            if self._should_rebalance():
                await self._rebalance_pairs()
            
            # Get signals from active pairs only
            for symbol in self.active_pairs:
                if symbol not in self.strategies:
                    continue
                
                try:
                    # Get current price from MetaApi
                    price_data = await self.connection.get_symbol_price(symbol)
                    if isinstance(price_data, dict):
                        if 'bid' in price_data and 'ask' in price_data:
                            current_price = (price_data['bid'] + price_data['ask']) / 2
                        else:
                            current_price = float(price_data.get('price', price_data.get('close', 1.0)))
                    else:
                        current_price = float(price_data)
                    
                    # Generate signal
                    signal = self.strategies[symbol].generate_signal(
                        symbol=symbol,
                        current_price=current_price,
                        stop_loss_pips=self.config.trading.stop_loss_pips,
                        take_profit_pips=self.config.trading.take_profit_pips
                    )
                    
                    if signal:
                        # Adjust confidence based on pair performance
                        performance = self.performance[symbol]
                        signal.confidence *= (performance.score / 15.0)  # Normalize score
                        signals.append(signal)
                        
                        self.logger.info(f"New trading signal: {signal.type} {signal.symbol} at {signal.price:.5f} - {signal.reason}")
                
                except Exception as e:
                    self.logger.error(f"Failed to get signal for {symbol}: {e}")
                    continue
            
            # Sort signals by confidence and return top ones
            signals.sort(key=lambda x: x.confidence, reverse=True)
            return signals[:self.config.trading.max_pairs]
            
        except Exception as e:
            self.logger.error(f"Error getting best signals: {e}")
            return []
    
    async def record_trade_result(self, trade_result: TradeResult):
        """Record the result of a completed trade"""
        try:
            symbol = trade_result.symbol
            if symbol not in self.performance:
                self.performance[symbol] = PairPerformance(symbol=symbol)
            
            performance = self.performance[symbol]
            performance.total_trades += 1
            
            if trade_result.profit > 0:
                performance.winning_trades += 1
                performance.total_profit += trade_result.profit
            else:
                performance.losing_trades += 1
                performance.total_loss += abs(trade_result.profit)
            
            # Update metrics
            if performance.total_trades > 0:
                performance.win_rate = (performance.winning_trades / performance.total_trades) * 100
            
            if performance.total_loss > 0:
                performance.profit_factor = performance.total_profit / performance.total_loss
            else:
                performance.profit_factor = float('inf') if performance.total_profit > 0 else 0.0
            
            # Update score
            performance.score = self._calculate_pair_score(performance)
            
            self.logger.info(f"Trade recorded for {symbol}: Profit {trade_result.profit:.2f}, "
                           f"Win Rate: {performance.win_rate:.1f}%, Total Trades: {performance.total_trades}")
            
        except Exception as e:
            self.logger.error(f"Failed to record trade result: {e}")
    
    def _select_active_pairs(self) -> List[str]:
        """Select active trading pairs based on performance"""
        if self.config.trading.pair_selection_method == "all":
            return self.config.trading.symbols[:self.config.trading.max_pairs]
        
        # Sort pairs by score
        sorted_pairs = sorted(
            self.performance.items(),
            key=lambda x: x[1].score,
            reverse=True
        )
        
        return [pair[0] for pair in sorted_pairs[:self.config.trading.max_pairs]]
    
    def _should_rebalance(self) -> bool:
        """Check if pairs should be rebalanced"""
        time_since_rebalance = datetime.now() - self.last_rebalance
        return time_since_rebalance >= timedelta(hours=self.config.trading.rebalance_hours)
    
    async def _rebalance_pairs(self):
        """Rebalance active trading pairs"""
        try:
            old_pairs = self.active_pairs.copy()
            self.active_pairs = self._select_active_pairs()
            self.last_rebalance = datetime.now()
            
            if old_pairs != self.active_pairs:
                self.logger.info(f"Pair selection updated. Active pairs: {self.active_pairs}")
                self._log_pair_scores()
            
        except Exception as e:
            self.logger.error(f"Failed to rebalance pairs: {e}")
    
    def _calculate_pair_score(self, performance: PairPerformance) -> float:
        """Calculate performance score for a pair"""
        if performance.total_trades == 0:
            return 15.0  # Default score for new pairs
        
        # Base score
        score = 10.0
        
        # Win rate bonus (0-5 points)
        win_rate_bonus = (performance.win_rate / 100.0) * 5.0
        score += win_rate_bonus
        
        # Profit factor bonus (0-5 points)
        if performance.profit_factor > 0:
            profit_factor_bonus = min(5.0, performance.profit_factor * 2.0)
            score += profit_factor_bonus
        
        # Volume bonus (more trades = more reliable)
        if performance.total_trades >= 10:
            score += 2.0
        elif performance.total_trades >= 5:
            score += 1.0
        
        return max(0.0, min(20.0, score))  # Clamp between 0 and 20
    
    def _log_pair_scores(self):
        """Log current pair scores"""
        for symbol in self.config.trading.symbols:
            if symbol in self.performance:
                perf = self.performance[symbol]
                self.logger.info(f"  {symbol}: Score {perf.score:.2f} "
                               f"(Win Rate: {perf.win_rate:.1f}%, Profit Factor: {perf.profit_factor:.2f})")
    
    def get_performance_summary(self) -> Dict[str, PairPerformance]:
        """Get performance summary for all pairs"""
        return self.performance.copy()
