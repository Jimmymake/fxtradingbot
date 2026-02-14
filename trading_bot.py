#!/usr/bin/env python3
"""
MetaTrader 5 Trading Bot with MetaApi Integration
Multi-pair trading with Moving Average Crossover strategy
"""

import asyncio
import json
import logging
import signal
import sys
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os

import pandas as pd
from metaapi_cloud_sdk import MetaApi

from config import Config
from logger import Logger
from multi_pair import MultiPairManager
from risk import RiskManager
from strategy import MovingAverageStrategy
from advanced_strategies import MultiStrategyManager, StrategyType
from advanced_risk import AdvancedRiskManager


class TradingBot:
    """Main trading bot class with MetaApi integration"""
    
    def __init__(self, config_path: str):
        """Initialize the trading bot"""
        self.config = Config.load(config_path)
        self.logger = Logger("trading.log")
        self.metaapi = None
        self.account = None
        self.multi_pair_mgr = None
        self.risk_manager = None
        self.running = False
        
    async def initialize(self):
        """Initialize MetaApi connection and components"""
        try:
            # Initialize MetaApi
            self.metaapi = MetaApi(self.config.metaapi.token)
            
            # Get account
            self.account = await self.metaapi.metatrader_account_api.get_account(
                self.config.metaapi.account_id
            )
            self.connection = None
            
            # Wait for account to be deployed (unless skip_deploy is set)
            if self.account.state != 'DEPLOYED':
                if getattr(self.config.metaapi, 'skip_deploy', False):
                    self.logger.warning(
                        f"Account {self.account.id} is not deployed but `skip_deploy` is True — skipping deploy. "
                        "You may not be able to connect until the account is deployed in MetaApi."
                    )
                else:
                    self.logger.info(f"Deploying account {self.account.id}...")
                    try:
                        await self.account.deploy()
                        await self.account.wait_connected()
                    except Exception as e:
                        # Better message when failure is due to missing permissions
                        if 'deployAccount' in str(e) or 'access' in str(e).lower():
                            self.logger.error(
                                "Deploy failed due to missing MetaApi permissions. "
                                "Create an API token with account-management permissions in metaapi.cloud or set `skip_deploy` to true for testing."
                            )
                        raise
            
            # Initialize components
            self.multi_pair_mgr = MultiPairManager(self.config, self.logger, None)  # Will set connection later
            self.risk_manager = RiskManager(self.config.risk, self.logger)
            
            # Initialize advanced systems (active strategies and filters loaded from config)
            self.advanced_strategies = MultiStrategyManager(self.config, self.logger)
            self.advanced_risk = AdvancedRiskManager(self.config, self.logger)
            
            # Apply active_strategies from config if present (otherwise manager keeps its defaults)
            if getattr(self.config.strategy, 'active_strategies', None):
                self.advanced_strategies.set_active_strategies_from_config(self.config.strategy.active_strategies)
            
            self.logger.info("Trading bot initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize trading bot: {e}")
            raise
    
    async def start(self):
        """Start the trading bot"""
        try:
            self.logger.info("Starting trading bot...")
            
            # Test connection
            await self.test_connection()
            
            # Start tasks
            self.running = True
            tasks = [
                asyncio.create_task(self.stream_market_data()),
                asyncio.create_task(self.evaluate_strategy()),
                asyncio.create_task(self.monitor_risk())
            ]
            
            self.logger.info("Trading bot started successfully")
            
            # Wait for all tasks
            await asyncio.gather(*tasks)
            
        except Exception as e:
            self.logger.error(f"Failed to start trading bot: {e}")
            raise
    
    async def stop(self):
        """Stop the trading bot"""
        self.logger.info("Stopping trading bot...")
        self.running = False
        
        if self.metaapi:
            self.metaapi.close()
        
        self.logger.info("Trading bot stopped")
    
    async def test_connection(self):
        """Test MetaApi connection"""
        try:
            # Test real MetaApi connection (only deploy if allowed)
            if not getattr(self.config.metaapi, 'skip_deploy', False):
                try:
                    await self.account.deploy()
                    await self.account.wait_connected()
                except Exception as e:
                    if 'deployAccount' in str(e) or 'access' in str(e).lower():
                        raise Exception(
                            f"MetaApi connection test failed: {e}\n"
                            "Hint: your API token lacks 'account management' permissions — "
                            "create a token with account management in metaapi.cloud or set METAAPI_SKIP_DEPLOY=true to skip deploy for testing."
                        )
                    raise
            
            # Get connection for trading operations
            self.connection = self.account.get_rpc_connection()
            await self.connection.connect()
            
            # Set connection in multi-pair manager
            self.multi_pair_mgr.connection = self.connection
            
            # Get account information
            account_info = await self.connection.get_account_information()
            self.logger.info(f"MetaApi connection successful!")
            self.logger.info(f"Account: {account_info['login']}, Balance: {account_info['balance']} {account_info['currency']}")
            self.logger.info(f"Account Type: {'Demo' if account_info['type'] == 'ACCOUNT_TRADE_MODE_DEMO' else 'Live'}")
            
        except Exception as e:
            raise Exception(f"MetaApi connection test failed: {e}")
    
    async def stream_market_data(self):
        """Stream market data for all configured symbols"""
        while self.running:
            try:
                for symbol in self.config.trading.symbols:
                    try:
                        # Get current price from MetaApi
                        price_data = await self.connection.get_symbol_price(symbol)
                        if isinstance(price_data, dict):
                            if 'bid' in price_data and 'ask' in price_data:
                                price = (price_data['bid'] + price_data['ask']) / 2
                            else:
                                price = float(price_data.get('price', price_data.get('close', 1.0)))
                        else:
                            price = float(price_data)
                        
                        # Update multi-pair manager
                        await self.multi_pair_mgr.update_price(symbol, price)
                        
                        # Update advanced systems
                        self.advanced_strategies.add_price(symbol, price, datetime.now())
                        self.advanced_risk.add_price_data(symbol, price, datetime.now())
                        
                    except Exception as e:
                        self.logger.error(f"Failed to get price for {symbol}: {e}")
                        continue
                
                await asyncio.sleep(1)  # Update every second
                
            except Exception as e:
                self.logger.error(f"Error in market data streaming: {e}")
                await asyncio.sleep(5)
    
    async def evaluate_strategy(self):
        """Evaluate trading strategy and execute trades using advanced multi-strategy system"""
        while self.running:
            try:
                # Get signals from both systems
                legacy_signals = await self.multi_pair_mgr.get_best_signals()
                advanced_signals = []
                
                # Generate advanced strategy signals
                for symbol in self.config.trading.symbols:
                    try:
                        # Get current price for advanced strategies
                        price_data = await self.connection.get_symbol_price(symbol)
                        if isinstance(price_data, dict):
                            if 'bid' in price_data and 'ask' in price_data:
                                current_price = (price_data['bid'] + price_data['ask']) / 2
                            else:
                                current_price = float(price_data.get('price', price_data.get('close', 1.0)))
                        else:
                            current_price = float(price_data)
                        
                        # Generate signals from all active strategies
                        signals = self.advanced_strategies.generate_signals(
                            symbol, current_price, 
                            self.config.trading.stop_loss_pips, 
                            self.config.trading.take_profit_pips
                        )
                        advanced_signals.extend(signals)
                        
                    except Exception as e:
                        self.logger.error(f"Failed to get advanced signals for {symbol}: {e}")
                        continue
                
                # Process legacy signals
                for signal in legacy_signals:
                    if signal:
                        self.logger.info(f"Legacy signal: {signal.type} {signal.symbol} at {signal.price} - {signal.reason}")
                        try:
                            await self.execute_trade(signal)
                        except Exception as e:
                            self.logger.error(f"Failed to execute legacy trade: {e}")
                
                # Process advanced signals
                if advanced_signals:
                    # Get the best signal
                    best_signal = self.advanced_strategies.get_best_signal(advanced_signals)
                    if best_signal:
                        self.logger.info(f"Advanced signal: {best_signal.type} {best_signal.symbol} at {best_signal.price} "
                                       f"(Strategy: {best_signal.strategy_type.value}, Confidence: {best_signal.confidence:.2f})")
                        try:
                            await self.execute_advanced_trade(best_signal)
                        except Exception as e:
                            self.logger.error(f"Failed to execute advanced trade: {e}")
                
                # Wait for next evaluation
                await asyncio.sleep(self.config.strategy.evaluation_interval)
                
            except Exception as e:
                self.logger.error(f"Error in strategy evaluation: {e}")
                await asyncio.sleep(5)
    
    async def monitor_risk(self):
        """Monitor risk metrics"""
        while self.running:
            try:
                # Get real account info from MetaApi
                account_info = await self.connection.get_account_information()
                
                # Update risk managers
                self.risk_manager.update_account_info(account_info)
                self.advanced_risk.update_account_info(account_info)
                
                # Check advanced risk limits
                should_stop, reason = self.advanced_risk.should_stop_trading()
                if should_stop:
                    self.logger.warning(f"Advanced risk limit exceeded: {reason}")
                    await self.stop()
                
                # Log risk metrics
                risk_metrics = self.advanced_risk.get_risk_metrics()
                self.logger.info(f"Risk Status: Drawdown {risk_metrics.current_drawdown:.2%}, "
                               f"Daily P&L {risk_metrics.daily_pnl:.2f}, "
                               f"Positions {risk_metrics.position_count}/{risk_metrics.max_positions}")
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error in risk monitoring: {e}")
                await asyncio.sleep(5)
    
    async def execute_trade(self, signal):
        """Execute a trade based on strategy signal"""
        self.logger.info(f"Executing trade signal: {signal.type} {signal.symbol} at {signal.price} "
                        f"(Confidence: {signal.confidence:.2f})")
        
        try:
            # Check if we already have a position for this symbol
            positions = await self.connection.get_positions()
            
            # Avoid duplicate trades in same direction
            for pos in positions:
                if (pos['symbol'] == signal.symbol and 
                    pos['type'] == signal.type):
                    self.logger.info(f"Position already exists for {signal.symbol} {signal.type}, skipping")
                    return
            
            # Place real order using MetaApi
            if signal.type == "BUY":
                order = await self.connection.create_market_buy_order(
                    symbol=signal.symbol,
                    volume=self.config.trading.lot_size,
                    stop_loss=signal.stop_loss,
                    take_profit=signal.take_profit
                )
            else:  # SELL
                order = await self.connection.create_market_sell_order(
                    symbol=signal.symbol,
                    volume=self.config.trading.lot_size,
                    stop_loss=signal.stop_loss,
                    take_profit=signal.take_profit
                )
            
            self.logger.info(f"Order placed successfully: {signal.type} {signal.symbol} "
                           f"{self.config.trading.lot_size} lots (Order ID: {order.get('id', 'N/A')})")
            
        except Exception as e:
            self.logger.error(f"Failed to execute trade: {e}")
            raise
    
    async def execute_advanced_trade(self, signal):
        """Execute a trade using advanced risk management"""
        self.logger.info(f"Executing advanced trade: {signal.type} {signal.symbol} at {signal.price} "
                        f"(Strategy: {signal.strategy_type.value}, Confidence: {signal.confidence:.2f})")
        
        try:
            # Check if we can open position using advanced risk management
            can_trade, reason = self.advanced_risk.can_open_position(signal)
            if not can_trade:
                self.logger.info(f"Advanced risk check failed: {reason}")
                return
            
            # Calculate optimal position size
            account_info = await self.connection.get_account_information()
            position_size = self.advanced_risk.calculate_position_size(signal, account_info['balance'])
            
            # Validate position size
            if position_size <= 0 or position_size > 1.0:
                self.logger.error(f"Invalid position size calculated: {position_size}")
                return
            
            # Optimize stop loss using ATR
            signal = self.advanced_risk.optimize_stop_loss(signal)
            
            # Check if we already have a position for this symbol
            positions = await self.connection.get_positions()
            
            # Avoid duplicate trades in same direction
            for pos in positions:
                if (pos['symbol'] == signal.symbol and 
                    pos['type'] == signal.type):
                    self.logger.info(f"Position already exists for {signal.symbol} {signal.type}, skipping")
                    return
            
            # Place real order using MetaApi
            if signal.type == "BUY":
                order = await self.connection.create_market_buy_order(
                    symbol=signal.symbol,
                    volume=position_size,
                    stop_loss=signal.stop_loss,
                    take_profit=signal.take_profit
                )
            else:  # SELL
                order = await self.connection.create_market_sell_order(
                    symbol=signal.symbol,
                    volume=position_size,
                    stop_loss=signal.stop_loss,
                    take_profit=signal.take_profit
                )
            
            # Add position to advanced risk tracking
            self.advanced_risk.add_position(signal, position_size)
            
            self.logger.info(f"Advanced order placed successfully: {signal.type} {signal.symbol} "
                           f"{position_size} lots (Strategy: {signal.strategy_type.value}, Order ID: {order.get('id', 'N/A')})")
            
        except Exception as e:
            self.logger.error(f"Failed to execute advanced trade: {e}")
            raise


async def run_backtest():
    """Run backtest mode"""
    from backtest import Backtest
    
    print("Running backtest mode...")
    backtest = Backtest("config.json")
    await backtest.run()


async def run_ai_demo():
    """Run AI demo mode"""
    from ai_demo import run_ai_demo_mode
    
    print("Running AI demo mode...")
    await run_ai_demo_mode()


async def main():
    """Main function"""
    # Check for different modes
    if len(sys.argv) > 1:
        if sys.argv[1] == "backtest":
            await run_backtest()
            return
        elif sys.argv[1] == "ai-demo":
            await run_ai_demo()
            return
    
    # Load configuration path
    config_path = "config.json"
    if "--config" in sys.argv:
        config_index = sys.argv.index("--config")
        if config_index + 1 < len(sys.argv):
            config_path = sys.argv[config_index + 1]
    
    # Create and start trading bot
    bot = TradingBot(config_path)
    
    # Setup signal handlers
    def signal_handler(signum, frame):
        print("\nReceived interrupt signal, stopping bot...")
        asyncio.create_task(bot.stop())
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        await bot.initialize()
        await bot.start()
    except KeyboardInterrupt:
        print("\nBot interrupted by user")
    except Exception as e:
        print(f"Bot failed: {e}")
    finally:
        await bot.stop()


if __name__ == "__main__":
    asyncio.run(main())
