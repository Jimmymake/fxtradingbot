# Python Trading Bot with MetaApi Integration

A professional trading bot built in Python that connects to MetaTrader 5 via MetaApi for automated forex trading.

## Features

- 🤖 **Multi-pair Trading**: Trade multiple currency pairs simultaneously
- 📊 **Moving Average Crossover Strategy**: Technical analysis-based trading signals
- 🛡️ **Risk Management**: Built-in risk controls and position sizing
- 🔄 **Dynamic Pair Selection**: Automatically selects best-performing pairs
- 📈 **Backtesting**: Historical data simulation and performance analysis
- 🧠 **AI Integration**: Framework for AI-powered trading strategies
- 🌐 **MetaApi Integration**: Official Python SDK for reliable MT5 connection

## Quick Start

### 1. Setup Environment

```bash
# Create virtual environment
python3 -m venv trading_bot_env
source trading_bot_env/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure MetaApi

Edit `config.json` with your MetaApi credentials:

```json
{
  "metaapi": {
    "token": "your_metaapi_token_here",
    "account_id": "your_metaapi_account_id_here"
  }
}
```

### 3. Run the Bot

```bash
# Activate environment
source trading_bot_env/bin/activate

# Run live trading
python trading_bot.py

# Run backtest
python trading_bot.py backtest

# Run AI demo
python trading_bot.py ai-demo
```

## Configuration

The bot uses `config.json` for configuration:

- **Trading Symbols**: Configure which currency pairs to trade
- **Risk Parameters**: Set lot sizes, stop-loss, take-profit levels
- **Strategy Settings**: Adjust moving average periods
- **MetaApi Credentials**: Your API token and account ID

## Trading Strategy

The bot uses a **Moving Average Crossover Strategy**:

- **Fast MA**: 10-period moving average
- **Slow MA**: 30-period moving average
- **Buy Signal**: When fast MA crosses above slow MA
- **Sell Signal**: When fast MA crosses below slow MA

## Risk Management

- Maximum open trades per symbol
- Daily loss limits
- Maximum drawdown protection
- Position sizing controls

## AI Integration

The bot includes a framework for AI integration:

- Simple AI prediction simulation
- Hybrid AI + Moving Average strategies
- Ensemble model predictions
- AI feature extraction

## MetaApi Setup

1. Create account at [MetaApi.cloud](https://metaapi.cloud)
2. Add your MT5 account
3. Get your API token and account ID
4. Update `config.json` with your credentials

## File Structure

```
trading_bot/
├── trading_bot.py      # Main bot application
├── config.py           # Configuration management
├── logger.py           # Logging system
├── strategy.py         # Trading strategy implementation
├── multi_pair.py       # Multi-pair trading manager
├── risk.py            # Risk management system
├── backtest.py        # Backtesting engine
├── ai_demo.py         # AI integration demos
├── config.json        # Configuration file
├── requirements.txt   # Python dependencies
└── README_PYTHON.md   # This file
```

## Dependencies

- `metaapi-cloud-sdk`: Official MetaApi Python SDK
- `pandas`: Data manipulation and analysis
- `numpy`: Numerical computing
- `asyncio`: Asynchronous programming

## Support

For issues and questions:
1. Check the logs in `trading.log`
2. Verify your MetaApi credentials
3. Ensure your MT5 account is properly connected
4. Review the configuration settings

## Disclaimer

This software is for educational and research purposes. Trading involves risk of loss. Always test thoroughly before live trading.
