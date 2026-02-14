#!/bin/bash

# Trading Bot Startup Script
# Handles connection issues and provides better monitoring

echo "🚀 Starting Trading Bot with Enhanced Connection Handling"
echo "=================================================="

# Check if virtual environment exists
if [ ! -d "trading_bot_env" ]; then
    echo "❌ Virtual environment not found. Please run setup first."
    exit 1
fi

# Activate virtual environment
source trading_bot_env/bin/activate

# Check if config file exists
if [ ! -f "config.json" ]; then
    echo "❌ Config file not found. Please check config.json"
    exit 1
fi

# Create log directory if it doesn't exist
mkdir -p logs

# Backup old log file
if [ -f "trading.log" ]; then
    timestamp=$(date +"%Y%m%d_%H%M%S")
    mv trading.log "logs/trading_${timestamp}.log"
    echo "📁 Backed up old log file to logs/trading_${timestamp}.log"
fi

# Create new log file with proper permissions
touch trading.log
chmod 644 trading.log

echo "✅ Environment setup complete"
echo "📊 Running performance check..."
python check_performance.py

echo ""
echo "🤖 Starting Trading Bot..."
echo "Press Ctrl+C to stop"
echo "=================================================="

# Start the bot with error handling
python trading_bot.py 2>&1 | tee -a trading.log

echo ""
echo "🛑 Trading Bot Stopped"
echo "📊 Final Performance Summary:"
python check_performance.py
