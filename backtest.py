"""
Backtesting engine for the trading bot
"""

import asyncio
import json
import random
from datetime import datetime, timedelta
from typing import Dict, List

import pandas as pd

from config import Config
from logger import Logger
from multi_pair import MultiPairManager, TradeResult
from strategy import MovingAverageStrategy


class Backtest:
    """Backtesting engine"""
    
    def __init__(self, config_path: str):
        """Initialize backtest"""
        # Load config but skip MetaApi validation for backtest
        self.config = self._load_config_for_backtest(config_path)
        self.logger = Logger("backtest.log")
        self.multi_pair_mgr = None
        self.trades = []
        self.initial_balance = 10000.0
        self.current_balance = self.initial_balance
        self.positions = {}  # symbol -> position data
    
    def _load_config_for_backtest(self, config_path: str):
        """Load config for backtest without MetaApi validation"""
        try:
            with open(config_path, 'r') as f:
                data = json.load(f)
            
            # Create a minimal config object for backtest
            class BacktestConfig:
                def __init__(self, data):
                    self.trading = type('TradingConfig', (), data.get('trading', {}))()
                    self.strategy = type('StrategyConfig', (), data.get('strategy', {}))()
                    self.risk = type('RiskConfig', (), data.get('risk', {}))()
                    self.logging = type('LoggingConfig', (), data.get('logging', {}))()
            
            return BacktestConfig(data)
            
        except Exception as e:
            raise Exception(f"Failed to load backtest configuration: {e}")
    
    async def run(self):
        """Run backtest"""
        try:
            self.logger.info("Starting backtest...")
            
            # Initialize multi-pair manager (without real account)
            self.multi_pair_mgr = MultiPairManager(self.config, self.logger, None)
            
            # Generate or load historical data
            historical_data = await self._load_historical_data()
            
            # Run simulation
            await self._simulate_trading(historical_data)
            
            # Calculate and display results
            self._display_results()
            
            # Save results
            self._save_results()
            
            self.logger.info("Backtest completed successfully")
            
        except Exception as e:
            self.logger.error(f"Backtest failed: {e}")
            raise
    
    async def _load_historical_data(self) -> Dict[str, List[Dict]]:
        """Load or generate historical data"""
        historical_data = {}
        
        for symbol in self.config.trading.symbols:
            try:
                # Try to load from file
                filename = f"historical_data_{symbol}.json"
                try:
                    with open(filename, 'r') as f:
                        data = json.load(f)
                        historical_data[symbol] = data
                        self.logger.info(f"Loaded {len(data)} historical data points for {symbol}")
                except FileNotFoundError:
                    # Generate sample data
                    self.logger.warning(f"Historical data file not found, creating sample data")
                    self.logger.info(f"Generating sample price data for backtest")
                    historical_data[symbol] = self._generate_sample_data(symbol)
                    self.logger.info(f"Loaded {len(historical_data[symbol])} historical data points for {symbol}")
                    
            except Exception as e:
                self.logger.error(f"Failed to load data for {symbol}: {e}")
                continue
        
        return historical_data
    
    def _generate_sample_data(self, symbol: str, days: int = 30) -> List[Dict]:
        """Generate sample price data for backtesting"""
        data = []
        base_price = 1.1000  # Base price for EURUSD
        
        # Adjust base price for different symbols
        if "GBP" in symbol:
            base_price = 1.2500
        elif "JPY" in symbol:
            base_price = 110.00
        elif "CHF" in symbol:
            base_price = 0.9000
        elif "AUD" in symbol:
            base_price = 0.7500
        elif "CAD" in symbol:
            base_price = 1.3500
        
        current_price = base_price
        start_time = datetime.now() - timedelta(days=days)
        
        for i in range(days * 24 * 60):  # Minute-by-minute data
            # Random walk with slight upward bias
            change = random.uniform(-0.0001, 0.0001)
            current_price += change
            
            # Add some volatility
            if random.random() < 0.1:  # 10% chance of larger move
                current_price += random.uniform(-0.001, 0.001)
            
            # Keep price in reasonable range
            current_price = max(base_price * 0.8, min(base_price * 1.2, current_price))
            
            timestamp = start_time + timedelta(minutes=i)
            
            data.append({
                "timestamp": timestamp.isoformat(),
                "open": current_price,
                "high": current_price + random.uniform(0, 0.0005),
                "low": current_price - random.uniform(0, 0.0005),
                "close": current_price,
                "volume": random.randint(100, 1000)
            })
        
        return data
    
    async def _simulate_trading(self, historical_data: Dict[str, List[Dict]]):
        """Simulate trading on historical data"""
        self.logger.info("Starting multi-pair trading simulation...")
        
        # Get all timestamps
        all_timestamps = set()
        for symbol_data in historical_data.values():
            for candle in symbol_data:
                all_timestamps.add(candle["timestamp"])
        
        # Sort timestamps
        sorted_timestamps = sorted(all_timestamps)
        
        # Simulate minute by minute
        for timestamp_str in sorted_timestamps:
            timestamp = datetime.fromisoformat(timestamp_str)
            
            # Update prices for all symbols
            for symbol, symbol_data in historical_data.items():
                # Find the candle for this timestamp
                candle = None
                for c in symbol_data:
                    if c["timestamp"] == timestamp_str:
                        candle = c
                        break
                
                if candle:
                    # Update price in multi-pair manager
                    await self.multi_pair_mgr.update_price(symbol, candle["close"])
            
            # Check for exit conditions on existing positions
            await self._check_exit_conditions(timestamp)
            
            # Get new signals
            signals = await self.multi_pair_mgr.get_best_signals()
            
            # Execute new trades
            for signal in signals:
                await self._execute_signal(signal, timestamp)
    
    async def _check_exit_conditions(self, timestamp: datetime):
        """Check exit conditions for existing positions"""
        positions_to_close = []
        
        for symbol, position in self.positions.items():
            try:
                # Get current price
                current_price = await self._get_price_at_time(symbol, timestamp)
                
                should_exit = False
                exit_price = 0.0
                exit_reason = ""
                
                # Check stop loss
                if position["type"] == "BUY" and current_price <= position["stop_loss"]:
                    should_exit = True
                    exit_price = position["stop_loss"]
                    exit_reason = "Stop Loss"
                elif position["type"] == "SELL" and current_price >= position["stop_loss"]:
                    should_exit = True
                    exit_price = position["stop_loss"]
                    exit_reason = "Stop Loss"
                
                # Check take profit
                if not should_exit:
                    if position["type"] == "BUY" and current_price >= position["take_profit"]:
                        should_exit = True
                        exit_price = position["take_profit"]
                        exit_reason = "Take Profit"
                    elif position["type"] == "SELL" and current_price <= position["take_profit"]:
                        should_exit = True
                        exit_price = position["take_profit"]
                        exit_reason = "Take Profit"
                
                if should_exit:
                    # Calculate profit
                    if position["type"] == "BUY":
                        profit = (exit_price - position["entry_price"]) * position["volume"] * 100000
                    else:  # SELL
                        profit = (position["entry_price"] - exit_price) * position["volume"] * 100000
                    
                    # Record trade result
                    trade_result = TradeResult(
                        symbol=symbol,
                        type=position["type"],
                        entry_price=position["entry_price"],
                        exit_price=exit_price,
                        profit=profit,
                        timestamp=timestamp
                    )
                    
                    await self.multi_pair_mgr.record_trade_result(trade_result)
                    self.trades.append(trade_result)
                    self.current_balance += profit
                    
                    self.logger.info(f"Closing position: {position['type']} {symbol} at {exit_price:.5f}, "
                                   f"Profit: {profit:.2f} ({profit/10:.1f} pips)")
                    
                    positions_to_close.append(symbol)
            
            except Exception as e:
                self.logger.error(f"Error checking exit conditions for {symbol}: {e}")
        
        # Close positions
        for symbol in positions_to_close:
            del self.positions[symbol]
    
    async def _execute_signal(self, signal, timestamp: datetime):
        """Execute a trading signal"""
        try:
            # Check if we already have a position for this symbol
            if signal.symbol in self.positions:
                return
            
            # Check if we have enough balance
            required_margin = signal.price * self.config.trading.lot_size * 100000 * 0.01  # 1% margin
            if self.current_balance < required_margin:
                return
            
            # Open position
            self.positions[signal.symbol] = {
                "type": signal.type,
                "entry_price": signal.price,
                "stop_loss": signal.stop_loss,
                "take_profit": signal.take_profit,
                "volume": self.config.trading.lot_size,
                "timestamp": timestamp
            }
            
            self.logger.info(f"Opening position: {signal.type} {signal.symbol} at {signal.price:.5f}")
            
        except Exception as e:
            self.logger.error(f"Failed to execute signal: {e}")
    
    async def _get_price_at_time(self, symbol: str, timestamp: datetime) -> float:
        """Get price for a symbol at a specific time"""
        # This is a simplified version - in real implementation,
        # you'd look up the actual price from historical data
        return 1.1000  # Placeholder
    
    def _display_results(self):
        """Display backtest results"""
        if not self.trades:
            self.logger.warning("No trades executed during backtest")
            return
        
        # Calculate metrics
        total_trades = len(self.trades)
        winning_trades = len([t for t in self.trades if t.profit > 0])
        losing_trades = total_trades - winning_trades
        win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
        
        total_profit = sum(t.profit for t in self.trades if t.profit > 0)
        total_loss = sum(abs(t.profit) for t in self.trades if t.profit < 0)
        net_profit = sum(t.profit for t in self.trades)
        
        profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')
        
        avg_win = total_profit / winning_trades if winning_trades > 0 else 0
        avg_loss = total_loss / losing_trades if losing_trades > 0 else 0
        
        largest_win = max((t.profit for t in self.trades if t.profit > 0), default=0)
        largest_loss = min((t.profit for t in self.trades if t.profit < 0), default=0)
        
        max_drawdown = self._calculate_max_drawdown()
        return_pct = ((self.current_balance - self.initial_balance) / self.initial_balance) * 100
        
        # Display results
        print("\n" + "="*60)
        print("BACKTEST RESULTS")
        print("="*60)
        print(f"Total Trades:        {total_trades}")
        print(f"Winning Trades:      {winning_trades}")
        print(f"Losing Trades:       {losing_trades}")
        print(f"Win Rate:            {win_rate:.2f}%")
        print(f"Total Profit:        {total_profit:.2f}")
        print(f"Total Loss:          {-total_loss:.2f}")
        print(f"Net Profit:          {net_profit:.2f}")
        print(f"Profit Factor:       {profit_factor:.2f}")
        print(f"Average Win:         {avg_win:.2f}")
        print(f"Average Loss:        {-avg_loss:.2f}")
        print(f"Largest Win:         {largest_win:.2f}")
        print(f"Largest Loss:        {largest_loss:.2f}")
        print(f"Max Drawdown:        {max_drawdown:.2f} ({max_drawdown/self.initial_balance*100:.2f}%)")
        print(f"Start Balance:       {self.initial_balance:.2f}")
        print(f"End Balance:         {self.current_balance:.2f}")
        print(f"Return:              {return_pct:.2f}%")
        print("="*60)
    
    def _calculate_max_drawdown(self) -> float:
        """Calculate maximum drawdown"""
        if not self.trades:
            return 0.0
        
        peak = self.initial_balance
        max_dd = 0.0
        current_balance = self.initial_balance
        
        for trade in self.trades:
            current_balance += trade.profit
            if current_balance > peak:
                peak = current_balance
            drawdown = peak - current_balance
            if drawdown > max_dd:
                max_dd = drawdown
        
        return max_dd
    
    def _save_results(self):
        """Save backtest results to file"""
        try:
            results = {
                "backtest_date": datetime.now().isoformat(),
                "initial_balance": self.initial_balance,
                "final_balance": self.current_balance,
                "total_trades": len(self.trades),
                "trades": [
                    {
                        "symbol": t.symbol,
                        "type": t.type,
                        "entry_price": t.entry_price,
                        "exit_price": t.exit_price,
                        "profit": t.profit,
                        "timestamp": t.timestamp.isoformat()
                    }
                    for t in self.trades
                ]
            }
            
            with open("backtest_results.json", "w") as f:
                json.dump(results, f, indent=2)
            
            self.logger.info("Results would be saved to: backtest_results.json")
            
        except Exception as e:
            self.logger.error(f"Failed to save results: {e}")
