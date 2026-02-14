"""
Risk management system
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional


@dataclass
class AccountInfo:
    """Account information structure"""
    login: str
    balance: float
    equity: float
    margin: float = 0.0
    free_margin: float = 0.0
    margin_level: float = 0.0
    currency: str = "USD"
    leverage: int = 100
    profit: float = 0.0


class RiskManager:
    """Risk management system"""
    
    def __init__(self, risk_config, logger):
        """Initialize risk manager"""
        self.config = risk_config
        self.logger = logger
        self.account_info: Optional[AccountInfo] = None
        self.daily_start_balance: Optional[float] = None
        self.daily_start_time: Optional[datetime] = None
        self.max_drawdown_reached: float = 0.0
    
    def update_account_info(self, account_info):
        """Update account information"""
        try:
            # Convert MetaApi account info to our format
            if isinstance(account_info, dict):
                self.account_info = AccountInfo(
                    login=str(account_info['login']),
                    balance=float(account_info['balance']),
                    equity=float(account_info.get('equity', account_info['balance'])),
                    margin=float(account_info.get('margin', 0.0)),
                    free_margin=float(account_info.get('freeMargin', 0.0)),
                    margin_level=float(account_info.get('marginLevel', 0.0)),
                    currency=account_info.get('currency', 'USD'),
                    leverage=int(account_info.get('leverage', 100)),
                    profit=float(account_info.get('profit', 0.0))
                )
            else:
                # Fallback for different account info formats
                self.account_info = AccountInfo(
                    login="unknown",
                    balance=float(account_info.balance),
                    equity=float(account_info.balance),
                    currency=getattr(account_info, 'currency', 'USD')
                )
            
            # Initialize daily tracking
            self._initialize_daily_tracking()
            
        except Exception as e:
            self.logger.error(f"Failed to update account info: {e}")
    
    def _initialize_daily_tracking(self):
        """Initialize daily tracking if needed"""
        now = datetime.now()
        
        # Reset daily tracking if it's a new day
        if (self.daily_start_time is None or 
            now.date() != self.daily_start_time.date()):
            self.daily_start_balance = self.account_info.balance
            self.daily_start_time = now
            self.max_drawdown_reached = 0.0
            self.logger.info(f"Daily tracking initialized. Start balance: {self.daily_start_balance:.2f}")
    
    def is_risk_limit_exceeded(self) -> bool:
        """Check if any risk limits are exceeded"""
        if not self.account_info:
            return False
        
        try:
            # Check daily loss limit
            if self._is_daily_loss_exceeded():
                self.logger.warning(f"Daily loss limit exceeded: {self._get_daily_loss():.2f}")
                return True
            
            # Check maximum drawdown
            if self._is_max_drawdown_exceeded():
                self.logger.warning(f"Maximum drawdown exceeded: {self._get_current_drawdown():.2f}%")
                return True
            
            # Check margin level
            if self._is_margin_level_low():
                self.logger.warning(f"Margin level too low: {self.account_info.margin_level:.2f}%")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking risk limits: {e}")
            return False
    
    def _is_daily_loss_exceeded(self) -> bool:
        """Check if daily loss limit is exceeded"""
        if not self.daily_start_balance or not self.account_info:
            return False
        
        daily_loss = self._get_daily_loss()
        return daily_loss > self.config.daily_loss_limit
    
    def _get_daily_loss(self) -> float:
        """Get current daily loss"""
        if not self.daily_start_balance or not self.account_info:
            return 0.0
        
        return max(0.0, self.daily_start_balance - self.account_info.balance)
    
    def _is_max_drawdown_exceeded(self) -> bool:
        """Check if maximum drawdown is exceeded"""
        if not self.daily_start_balance or not self.account_info:
            return False
        
        current_drawdown = self._get_current_drawdown()
        self.max_drawdown_reached = max(self.max_drawdown_reached, current_drawdown)
        
        return current_drawdown > self.config.max_drawdown_percent
    
    def _get_current_drawdown(self) -> float:
        """Get current drawdown percentage"""
        if not self.daily_start_balance or not self.account_info:
            return 0.0
        
        if self.daily_start_balance == 0:
            return 0.0
        
        drawdown = ((self.daily_start_balance - self.account_info.balance) / 
                   self.daily_start_balance) * 100
        return max(0.0, drawdown)
    
    def _is_margin_level_low(self) -> bool:
        """Check if margin level is too low"""
        if not self.account_info or self.account_info.margin_level == 0:
            return False
        
        # Consider margin level low if below 200%
        return self.account_info.margin_level < 200.0
    
    def can_open_new_trade(self) -> bool:
        """Check if a new trade can be opened"""
        if not self.account_info:
            return False
        
        try:
            # Check if risk limits are exceeded
            if self.is_risk_limit_exceeded():
                return False
            
            # Check if we have enough free margin
            if self.account_info.free_margin <= 0:
                self.logger.warning("Insufficient free margin for new trades")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking if new trade can be opened: {e}")
            return False
    
    def get_risk_summary(self) -> dict:
        """Get risk summary"""
        if not self.account_info:
            return {}
        
        return {
            "account_balance": self.account_info.balance,
            "account_equity": self.account_info.equity,
            "free_margin": self.account_info.free_margin,
            "margin_level": self.account_info.margin_level,
            "daily_loss": self._get_daily_loss(),
            "daily_loss_limit": self.config.daily_loss_limit,
            "current_drawdown": self._get_current_drawdown(),
            "max_drawdown_limit": self.config.max_drawdown_percent,
            "max_drawdown_reached": self.max_drawdown_reached,
            "can_open_trade": self.can_open_new_trade(),
            "risk_limits_exceeded": self.is_risk_limit_exceeded()
        }
