#!/usr/bin/env python3
"""
Trading Bot Performance Checker
Analyzes bot performance and provides summary
"""

import json
import re
from datetime import datetime, timedelta
from collections import defaultdict

def parse_log_file(log_file="trading.log"):
    """Parse trading log file and extract performance data"""
    trades = []
    errors = []
    signals = []
    
    try:
        with open(log_file, 'r') as f:
            for line in f:
                # Extract trade signals
                if "Advanced signal:" in line:
                    match = re.search(r'Advanced signal: (\w+) (\w+) at ([\d.]+) \(Strategy: (\w+), Confidence: ([\d.]+)\)', line)
                    if match:
                        signals.append({
                            'type': match.group(1),
                            'symbol': match.group(2),
                            'price': float(match.group(3)),
                            'strategy': match.group(4),
                            'confidence': float(match.group(5)),
                            'time': extract_time(line)
                        })
                
                # Extract executed trades
                elif "Advanced order placed successfully:" in line:
                    match = re.search(r'Advanced order placed successfully: (\w+) (\w+) ([\d.]+) lots \(Strategy: (\w+)', line)
                    if match:
                        trades.append({
                            'type': match.group(1),
                            'symbol': match.group(2),
                            'size': float(match.group(3)),
                            'strategy': match.group(4),
                            'time': extract_time(line)
                        })
                
                # Extract errors
                elif "ERROR:" in line:
                    errors.append({
                        'message': line.strip(),
                        'time': extract_time(line)
                    })
    
    except FileNotFoundError:
        print(f"Log file {log_file} not found")
        return [], [], []
    
    return trades, errors, signals

def extract_time(line):
    """Extract timestamp from log line"""
    match = re.search(r'\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]', line)
    if match:
        return datetime.strptime(match.group(1), '%Y-%m-%d %H:%M:%S')
    return None

def analyze_performance(trades, errors, signals):
    """Analyze trading performance"""
    print("=" * 60)
    print("🤖 TRADING BOT PERFORMANCE SUMMARY")
    print("=" * 60)
    
    # Signal Analysis
    print(f"\n📊 SIGNAL ANALYSIS:")
    print(f"Total Signals Generated: {len(signals)}")
    
    if signals:
        strategy_counts = defaultdict(int)
        confidence_scores = []
        
        for signal in signals:
            strategy_counts[signal['strategy']] += 1
            confidence_scores.append(signal['confidence'])
        
        print(f"Signals by Strategy:")
        for strategy, count in strategy_counts.items():
            print(f"  {strategy}: {count} signals")
        
        if confidence_scores:
            avg_confidence = sum(confidence_scores) / len(confidence_scores)
            print(f"Average Confidence: {avg_confidence:.2f}")
    
    # Trade Analysis
    print(f"\n💰 TRADE ANALYSIS:")
    print(f"Total Trades Executed: {len(trades)}")
    
    if trades:
        strategy_trades = defaultdict(int)
        symbol_trades = defaultdict(int)
        
        for trade in trades:
            strategy_trades[trade['strategy']] += 1
            symbol_trades[trade['symbol']] += 1
        
        print(f"Trades by Strategy:")
        for strategy, count in strategy_trades.items():
            print(f"  {strategy}: {count} trades")
        
        print(f"Trades by Symbol:")
        for symbol, count in symbol_trades.items():
            print(f"  {symbol}: {count} trades")
    
    # Error Analysis
    print(f"\n⚠️  ERROR ANALYSIS:")
    print(f"Total Errors: {len(errors)}")
    
    if errors:
        error_types = defaultdict(int)
        for error in errors:
            if "timeout" in error['message'].lower():
                error_types['timeout'] += 1
            elif "connection" in error['message'].lower():
                error_types['connection'] += 1
            elif "failed to get" in error['message'].lower():
                error_types['data_fetch'] += 1
            else:
                error_types['other'] += 1
        
        print(f"Error Types:")
        for error_type, count in error_types.items():
            print(f"  {error_type}: {count} errors")
    
    # Recent Activity
    print(f"\n🕐 RECENT ACTIVITY (Last 10 minutes):")
    recent_time = datetime.now() - timedelta(minutes=10)
    
    recent_signals = [s for s in signals if s['time'] and s['time'] > recent_time]
    recent_trades = [t for t in trades if t['time'] and t['time'] > recent_time]
    recent_errors = [e for e in errors if e['time'] and e['time'] > recent_time]
    
    print(f"Recent Signals: {len(recent_signals)}")
    print(f"Recent Trades: {len(recent_trades)}")
    print(f"Recent Errors: {len(recent_errors)}")
    
    # Strategy Performance
    print(f"\n🎯 STRATEGY PERFORMANCE:")
    if signals and trades:
        signal_to_trade_ratio = len(trades) / len(signals) * 100
        print(f"Signal-to-Trade Conversion: {signal_to_trade_ratio:.1f}%")
        
        # Most active strategy
        if strategy_counts:
            most_active = max(strategy_counts.items(), key=lambda x: x[1])
            print(f"Most Active Strategy: {most_active[0]} ({most_active[1]} signals)")
    
    print("\n" + "=" * 60)
    print("✅ Analysis Complete!")
    print("=" * 60)

def main():
    """Main function"""
    print(f"Analyzing trading bot performance...")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    trades, errors, signals = parse_log_file()
    analyze_performance(trades, errors, signals)

if __name__ == "__main__":
    main()
