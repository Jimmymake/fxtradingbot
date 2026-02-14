"""
Configuration management for the trading bot
"""

import json
import os
from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class MetaApiConfig:
    """MetaApi configuration"""
    token: str
    account_id: str
    # If true, the bot will skip calling account.deploy() (useful when the API token
    # does not have account-management permissions and you only want to run tests)
    skip_deploy: bool = False


@dataclass
class TradingConfig:
    """Trading configuration"""
    symbols: List[str] = field(default_factory=lambda: ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "USDCAD"])
    max_pairs: int = 3
    lot_size: float = 0.1
    stop_loss_pips: int = 50
    take_profit_pips: int = 100
    pair_selection_method: str = "performance"  # "performance", "random", "all"
    rebalance_hours: int = 24


@dataclass
class StrategyConfig:
    """Strategy configuration"""
    fast_period: int = 10
    slow_period: int = 30
    evaluation_interval: int = 60  # seconds
    min_trade_interval: int = 300  # seconds between trades on same pair
    volatility_threshold: float = 0.001  # minimum volatility to trade
    trend_confirmation_periods: int = 3  # periods for trend confirmation
    # Multi-strategy: which strategies are active (names: trend_following, mean_reversion, breakout, scalping, momentum, range_grid, carry_bias, volatility_breakout, correlation_fade, liquidity)
    active_strategies: List[str] = field(default_factory=lambda: ["mean_reversion", "breakout", "scalping"])
    strategy_weights: Dict[str, float] = field(default_factory=dict)
    # Carry bias: symbol -> "BUY" or "SELL" (e.g. {"AUDUSD": "BUY", "USDJPY": "SELL"})
    carry_bias: Dict[str, str] = field(default_factory=dict)
    # Correlation fade: symbol -> correlated pair (e.g. {"EURUSD": "GBPUSD"})
    correlation_pairs: Dict[str, str] = field(default_factory=dict)
    # Filters
    adx_min: float = 0  # 0 = off; e.g. 25 = only allow trend/breakout when ADX >= 25
    session_trading_only: bool = False
    session_start_utc: int = 8
    session_end_utc: int = 17


@dataclass
class RiskConfig:
    """Risk management configuration"""
    max_open_trades: int = 5
    daily_loss_limit: float = 100.0
    max_drawdown_percent: float = 5.0
    stop_trading_on_loss: bool = True


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str = "INFO"
    file: str = "trading.log"
    console: bool = True


@dataclass
class Config:
    """Main configuration class"""
    metaapi: MetaApiConfig
    trading: TradingConfig = field(default_factory=TradingConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    
    @classmethod
    def load(cls, config_path: str) -> 'Config':
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                data = json.load(f)
            
            # Load MetaApi config
            metaapi_data = data.get('metaapi', {})
            metaapi = MetaApiConfig(
                token=metaapi_data.get('token', ''),
                account_id=metaapi_data.get('account_id', ''),
                skip_deploy=metaapi_data.get('skip_deploy', False)
            )
            
            # Load trading config
            trading_data = data.get('trading', {})
            trading = TradingConfig(
                symbols=trading_data.get('symbols', ["EURUSD", "GBPUSD", "USDJPY"]),
                max_pairs=trading_data.get('max_pairs', 3),
                lot_size=trading_data.get('lot_size', 0.1),
                stop_loss_pips=trading_data.get('stop_loss_pips', 50),
                take_profit_pips=trading_data.get('take_profit_pips', 100),
                pair_selection_method=trading_data.get('pair_selection_method', 'performance'),
                rebalance_hours=trading_data.get('rebalance_hours', 24)
            )
            
            # Load strategy config
            strategy_data = data.get('strategy', {})
            strategy = StrategyConfig(
                fast_period=strategy_data.get('fast_period', 10),
                slow_period=strategy_data.get('slow_period', 30),
                evaluation_interval=strategy_data.get('evaluation_interval', 60),
                min_trade_interval=strategy_data.get('min_trade_interval', 300),
                volatility_threshold=strategy_data.get('volatility_threshold', 0.001),
                trend_confirmation_periods=strategy_data.get('trend_confirmation_periods', 3),
                active_strategies=strategy_data.get('active_strategies', ["mean_reversion", "breakout", "scalping"]),
                strategy_weights=strategy_data.get('strategy_weights', {}),
                carry_bias=strategy_data.get('carry_bias', {}),
                correlation_pairs=strategy_data.get('correlation_pairs', {}),
                adx_min=float(strategy_data.get('adx_min', 0)),
                session_trading_only=strategy_data.get('session_trading_only', False),
                session_start_utc=int(strategy_data.get('session_start_utc', 8)),
                session_end_utc=int(strategy_data.get('session_end_utc', 17)),
            )
            
            # Load risk config
            risk_data = data.get('risk', {})
            risk = RiskConfig(
                max_open_trades=risk_data.get('max_open_trades', 5),
                daily_loss_limit=risk_data.get('daily_loss_limit', 100.0),
                max_drawdown_percent=risk_data.get('max_drawdown_percent', 5.0),
                stop_trading_on_loss=risk_data.get('stop_trading_on_loss', True)
            )
            
            # Load logging config
            logging_data = data.get('logging', {})
            logging = LoggingConfig(
                level=logging_data.get('level', 'INFO'),
                file=logging_data.get('file', 'trading.log'),
                console=logging_data.get('console', True)
            )
            
            # Load from environment variables if not set in config
            cls._load_from_env(metaapi, trading, strategy, risk, logging)
            
            # Validate configuration
            cls._validate_config(metaapi, trading, strategy, risk, logging)
            
            return cls(
                metaapi=metaapi,
                trading=trading,
                strategy=strategy,
                risk=risk,
                logging=logging
            )
            
        except FileNotFoundError:
            raise Exception(f"Configuration file not found: {config_path}")
        except json.JSONDecodeError as e:
            raise Exception(f"Invalid JSON in configuration file: {e}")
        except Exception as e:
            raise Exception(f"Failed to load configuration: {e}")
    
    @classmethod
    def _load_from_env(cls, metaapi: MetaApiConfig, trading: TradingConfig, 
                      strategy: StrategyConfig, risk: RiskConfig, logging: LoggingConfig):
        """Load configuration from environment variables"""
        # MetaApi configuration
        if not metaapi.token:
            metaapi.token = os.getenv('METAAPI_TOKEN', '')
        if not metaapi.account_id:
            metaapi.account_id = os.getenv('METAAPI_ACCOUNT_ID', '')
        # Allow overriding deploy behavior from environment (1/true/yes => True)
        if os.getenv('METAAPI_SKIP_DEPLOY'):
            val = os.getenv('METAAPI_SKIP_DEPLOY')
            metaapi.skip_deploy = str(val).lower() in ("1", "true", "yes")
        
        # Trading configuration
        if os.getenv('TRADING_SYMBOL'):
            trading.symbols = [os.getenv('TRADING_SYMBOL')]
        
        if os.getenv('TRADING_LOT_SIZE'):
            try:
                trading.lot_size = float(os.getenv('TRADING_LOT_SIZE'))
            except ValueError:
                pass
        
        if os.getenv('TRADING_STOP_LOSS'):
            try:
                trading.stop_loss_pips = int(os.getenv('TRADING_STOP_LOSS'))
            except ValueError:
                pass
        
        if os.getenv('TRADING_TAKE_PROFIT'):
            try:
                trading.take_profit_pips = int(os.getenv('TRADING_TAKE_PROFIT'))
            except ValueError:
                pass
    
    @classmethod
    def _validate_config(cls, metaapi: MetaApiConfig, trading: TradingConfig,
                        strategy: StrategyConfig, risk: RiskConfig, logging: LoggingConfig):
        """Validate configuration"""
        if not metaapi.token:
            raise Exception("MetaApi token is required")
        if not metaapi.account_id:
            raise Exception("MetaApi account ID is required")
        if not trading.symbols:
            raise Exception("At least one trading symbol is required")
        if trading.lot_size <= 0:
            raise Exception("Lot size must be positive")
        if trading.stop_loss_pips <= 0:
            raise Exception("Stop loss pips must be positive")
        if trading.take_profit_pips <= 0:
            raise Exception("Take profit pips must be positive")
        if strategy.fast_period >= strategy.slow_period:
            raise Exception("Fast period must be less than slow period")
        if risk.max_open_trades <= 0:
            raise Exception("Max open trades must be positive")
        if risk.daily_loss_limit <= 0:
            raise Exception("Daily loss limit must be positive")
    
    @classmethod
    def get_default_config(cls) -> 'Config':
        """Get default configuration"""
        return cls(
            metaapi=MetaApiConfig(
                token="your_metaapi_token_here",
                account_id="your_metaapi_account_id_here"
            ),
            trading=TradingConfig(),
            strategy=StrategyConfig(),
            risk=RiskConfig(),
            logging=LoggingConfig()
        )
