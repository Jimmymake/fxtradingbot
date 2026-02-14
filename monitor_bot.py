#!/usr/bin/env python3
"""
Trading Bot Monitor
Monitors bot performance and handles connection issues
"""

import asyncio
import json
import time
from datetime import datetime
import subprocess
import signal
import sys

class BotMonitor:
    def __init__(self):
        self.bot_process = None
        self.restart_count = 0
        self.max_restarts = 5
        self.last_restart = 0
        self.restart_delay = 30  # seconds
        
    def start_bot(self):
        """Start the trading bot"""
        try:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting trading bot...")
            self.bot_process = subprocess.Popen(
                ["python", "trading_bot.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            return True
        except Exception as e:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Failed to start bot: {e}")
            return False
    
    def stop_bot(self):
        """Stop the trading bot"""
        if self.bot_process:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Stopping trading bot...")
            self.bot_process.terminate()
            try:
                self.bot_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.bot_process.kill()
            self.bot_process = None
    
    def monitor_bot(self):
        """Monitor bot output and restart if needed"""
        if not self.bot_process:
            return False
            
        # Check if process is still running
        if self.bot_process.poll() is not None:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Bot process ended unexpectedly")
            return False
            
        # Read output
        try:
            line = self.bot_process.stdout.readline()
            if line:
                print(f"[BOT] {line.strip()}")
                
                # Check for critical errors that require restart
                if any(error in line.lower() for error in [
                    "connection failed",
                    "socket error",
                    "timeout exception",
                    "failed to connect"
                ]):
                    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Detected connection error, will restart if needed")
                    
        except Exception as e:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error reading bot output: {e}")
            
        return True
    
    def should_restart(self):
        """Check if bot should be restarted"""
        current_time = time.time()
        
        # Don't restart too frequently
        if current_time - self.last_restart < self.restart_delay:
            return False
            
        # Don't restart too many times
        if self.restart_count >= self.max_restarts:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Max restarts reached ({self.max_restarts})")
            return False
            
        return True
    
    def restart_bot(self):
        """Restart the trading bot"""
        if not self.should_restart():
            return False
            
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Restarting bot (attempt {self.restart_count + 1}/{self.max_restarts})")
        
        self.stop_bot()
        time.sleep(5)  # Wait before restart
        
        if self.start_bot():
            self.restart_count += 1
            self.last_restart = time.time()
            return True
        else:
            return False
    
    def run(self):
        """Main monitoring loop"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting bot monitor...")
        
        # Start bot initially
        if not self.start_bot():
            print("Failed to start bot initially")
            return
            
        try:
            while True:
                if not self.monitor_bot():
                    # Bot stopped, try to restart
                    if not self.restart_bot():
                        print("Failed to restart bot, exiting monitor")
                        break
                        
                time.sleep(1)  # Check every second
                
        except KeyboardInterrupt:
            print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Monitor interrupted by user")
        except Exception as e:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Monitor error: {e}")
        finally:
            self.stop_bot()
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Monitor stopped")

def signal_handler(signum, frame):
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Received signal {signum}, stopping monitor...")
    sys.exit(0)

if __name__ == "__main__":
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    monitor = BotMonitor()
    monitor.run()
