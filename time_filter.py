"""
TIME FILTER MODULE FOR MTF ENGINE v4
=====================================
Filters out bad trading times:
- Dead zones (low liquidity)
- Weekends (reduced volume)
- Major economic events
- Pre/post major announcements

Ensures trades only during optimal conditions
"""

from datetime import datetime, timezone, timedelta
from typing import Tuple, Dict, List
from dataclasses import dataclass
from enum import Enum

# ==============================================================================
# CONFIGURATION
# ==============================================================================

class TradingSession(Enum):
    ASIA = "asia"
    LONDON = "london"
    NEW_YORK = "new_york"
    DEAD_ZONE = "dead_zone"

@dataclass
class TradingHoursConfig:
    """Configuration for trading hours filter"""
    
    # Session preferences
    allow_weekends: bool = False          # Trade on weekends?
    allow_dead_zone: bool = False         # Trade 2am-6am UTC?
    
    # Liquidity requirements
    min_liquidity_level: str = "MODERATE"  # LOW, MODERATE, HIGH
    
    # Event avoidance
    avoid_fomc: bool = True               # Avoid FOMC meetings
    avoid_nfp: bool = True                # Avoid NFP (jobs report)
    avoid_cpi: bool = True                # Avoid CPI releases
    event_buffer_hours: int = 1           # Hours before/after event
    
    # Custom blackout times (UTC 24h format)
    blackout_hours: List[Tuple[int, int]] = None  # [(start, end), ...]

# ==============================================================================
# MAJOR ECONOMIC EVENTS CALENDAR
# ==============================================================================

class EconomicCalendar:
    """Track major economic events that affect crypto markets"""
    
    # Major recurring events (monthly)
    RECURRING_EVENTS = {
        'FOMC': {
            'description': 'FOMC Interest Rate Decision',
            'typical_days': [1, 15],  # Typically 1st and 3rd Wednesday
            'hour_utc': 19,           # 2pm ET = 7pm UTC
            'impact': 'HIGH'
        },
        'NFP': {
            'description': 'Non-Farm Payrolls',
            'typical_days': [5],      # First Friday of month
            'hour_utc': 13,           # 8:30am ET = 1:30pm UTC
            'impact': 'HIGH'
        },
        'CPI': {
            'description': 'Consumer Price Index',
            'typical_days': [10, 11, 12, 13, 14],  # Usually mid-month
            'hour_utc': 13,           # 8:30am ET = 1:30pm UTC
            'impact': 'HIGH'
        }
    }
    
    # Specific known events (add as needed)
    KNOWN_EVENTS = [
        # Format: (datetime_utc, event_name, impact)
        # Example:
        # (datetime(2025, 1, 29, 19, 0), "FOMC Decision", "HIGH"),
        # (datetime(2025, 2, 7, 13, 30), "NFP Release", "HIGH"),
    ]
    
    @staticmethod
    def is_near_major_event(check_time: datetime, buffer_hours: int = 1) -> Tuple[bool, str]:
        """Check if time is near a major economic event"""
        
        # Check known specific events
        for event_time, event_name, impact in EconomicCalendar.KNOWN_EVENTS:
            time_diff = abs((check_time - event_time).total_seconds())
            if time_diff < (buffer_hours * 3600):
                return True, f"{event_name} in {time_diff/3600:.1f}h"
        
        # Check recurring patterns (simplified - in production use actual calendar)
        # For now, just flag typical event days
        if check_time.day in [1, 5, 10, 11, 12, 13, 14, 15]:
            if 12 <= check_time.hour <= 20:  # Event window
                return False, "Possible event day (check economic calendar)"
        
        return False, "No major events detected"

# ==============================================================================
# TIME FILTER ENGINE
# ==============================================================================

class TradingTimeFilter:
    """Main time filter engine"""
    
    def __init__(self, config: TradingHoursConfig = None):
        self.config = config or TradingHoursConfig()
    
    def get_current_session(self, check_time: datetime) -> TradingSession:
        """Determine which trading session is active"""
        
        hour = check_time.hour
        
        # Dead Zone: 2am-6am UTC (no major markets)
        if 2 <= hour < 6:
            return TradingSession.DEAD_ZONE
        
        # Asia: 11pm-7am UTC (Tokyo, Hong Kong, Singapore)
        if hour >= 23 or hour < 7:
            return TradingSession.ASIA
        
        # London: 8am-4pm UTC (London, Frankfurt)
        if 8 <= hour < 16:
            return TradingSession.LONDON
        
        # New York: 1pm-9pm UTC (New York, overlap with London)
        if 13 <= hour < 21:
            return TradingSession.NEW_YORK
        
        # Transition periods
        return TradingSession.ASIA
    
    def get_liquidity_level(self, session: TradingSession, is_weekend: bool) -> str:
        """Determine liquidity level for current conditions"""
        
        if is_weekend:
            return "LOW"
        
        if session == TradingSession.DEAD_ZONE:
            return "VERY_LOW"
        
        if session == TradingSession.NEW_YORK:
            return "HIGH"  # Best liquidity
        
        if session == TradingSession.LONDON:
            return "HIGH"  # Also excellent
        
        if session == TradingSession.ASIA:
            return "MODERATE"
        
        return "MODERATE"
    
    def is_weekend(self, check_time: datetime) -> bool:
        """Check if it's weekend"""
        # Saturday = 5, Sunday = 6
        return check_time.weekday() >= 5
    
    def is_in_blackout(self, check_time: datetime) -> Tuple[bool, str]:
        """Check if time falls in custom blackout period"""
        
        if not self.config.blackout_hours:
            return False, ""
        
        hour = check_time.hour
        
        for start, end in self.config.blackout_hours:
            if start <= hour < end:
                return True, f"Blackout period ({start:02d}:00-{end:02d}:00 UTC)"
        
        return False, ""
    
    def should_trade_now(self, check_time: datetime = None) -> Tuple[bool, Dict]:
        """
        Master filter: Determine if current time is suitable for trading
        
        Returns:
            (can_trade: bool, details: dict)
        """
        
        if check_time is None:
            check_time = datetime.now(timezone.utc)
        
        details = {
            'timestamp': check_time.isoformat(),
            'day': check_time.strftime('%A'),
            'hour_utc': check_time.hour,
            'session': None,
            'liquidity': None,
            'reasons': [],
            'warnings': []
        }
        
        # 1. Check weekend
        is_weekend = self.is_weekend(check_time)
        if is_weekend:
            details['warnings'].append("Weekend - Reduced volume")
            if not self.config.allow_weekends:
                details['reasons'].append("Weekend trading disabled")
                return False, details
        
        # 2. Check session and liquidity
        session = self.get_current_session(check_time)
        liquidity = self.get_liquidity_level(session, is_weekend)
        
        details['session'] = session.value
        details['liquidity'] = liquidity
        
        # 3. Check dead zone
        if session == TradingSession.DEAD_ZONE:
            details['warnings'].append("Dead zone - No major markets open")
            if not self.config.allow_dead_zone:
                details['reasons'].append("Dead zone trading disabled")
                return False, details
        
        # 4. Check liquidity requirements
        liquidity_levels = {"VERY_LOW": 0, "LOW": 1, "MODERATE": 2, "HIGH": 3}
        required_level = liquidity_levels.get(self.config.min_liquidity_level, 2)
        current_level = liquidity_levels.get(liquidity, 2)
        
        if current_level < required_level:
            details['reasons'].append(
                f"Liquidity too low ({liquidity} < {self.config.min_liquidity_level})"
            )
            return False, details
        
        # 5. Check custom blackout periods
        in_blackout, blackout_msg = self.is_in_blackout(check_time)
        if in_blackout:
            details['reasons'].append(blackout_msg)
            return False, details
        
        # 6. Check major economic events
        near_event, event_msg = EconomicCalendar.is_near_major_event(
            check_time, 
            self.config.event_buffer_hours
        )
        
        if near_event:
            if "FOMC" in event_msg and self.config.avoid_fomc:
                details['reasons'].append(f"Major event: {event_msg}")
                return False, details
            elif "NFP" in event_msg and self.config.avoid_nfp:
                details['reasons'].append(f"Major event: {event_msg}")
                return False, details
            elif "CPI" in event_msg and self.config.avoid_cpi:
                details['reasons'].append(f"Major event: {event_msg}")
                return False, details
            else:
                details['warnings'].append(event_msg)
        
        # All checks passed
        return True, details
    
    def get_status_string(self, details: Dict) -> str:
        """Format status for display"""
        
        session_emojis = {
            'asia': '🌏',
            'london': '🇬🇧',
            'new_york': '🇺🇸',
            'dead_zone': '💤'
        }
        
        liquidity_emojis = {
            'VERY_LOW': '🔴',
            'LOW': '🟠',
            'MODERATE': '🟡',
            'HIGH': '🟢'
        }
        
        session_emoji = session_emojis.get(details['session'], '⚪')
        liquidity_emoji = liquidity_emojis.get(details['liquidity'], '⚪')
        
        status = (
            f"{session_emoji} {details['session'].upper()} Session | "
            f"{liquidity_emoji} {details['liquidity']} Liquidity | "
            f"{details['hour_utc']:02d}:00 UTC"
        )
        
        if details['warnings']:
            status += f" | ⚠️ {', '.join(details['warnings'])}"
        
        return status
    
    def get_next_trading_window(self, check_time: datetime = None) -> Tuple[datetime, str]:
        """Find next suitable trading time"""
        
        if check_time is None:
            check_time = datetime.now(timezone.utc)
        
        # Check next 72 hours
        for hours_ahead in range(1, 73):
            future_time = check_time + timedelta(hours=hours_ahead)
            can_trade, details = self.should_trade_now(future_time)
            
            if can_trade:
                return future_time, self.get_status_string(details)
        
        return None, "No suitable trading window in next 72 hours"

# ==============================================================================
# CONVENIENCE FUNCTIONS
# ==============================================================================

def check_trading_time(config: TradingHoursConfig = None) -> Tuple[bool, str, Dict]:
    """
    Quick check if current time is good for trading
    
    Returns:
        (can_trade, status_string, details)
    """
    
    filter = TradingTimeFilter(config)
    can_trade, details = filter.should_trade_now()
    status = filter.get_status_string(details)
    
    return can_trade, status, details

def get_recommended_hours() -> List[Tuple[int, int]]:
    """Get recommended UTC hours for trading"""
    return [
        (8, 16),   # London session
        (13, 21),  # New York session (overlaps with London)
    ]

# ==============================================================================
# EXAMPLE USAGE
# ==============================================================================

if __name__ == "__main__":
    print("="*70)
    print("TIME FILTER - CURRENT STATUS")
    print("="*70)
    
    # Create filter with default config
    filter = TradingTimeFilter()
    
    # Check current time
    can_trade, details = filter.should_trade_now()
    status = filter.get_status_string(details)
    
    print(f"\n{status}\n")
    
    if can_trade:
        print("✅ GOOD TRADING TIME")
        print(f"   Session: {details['session'].upper()}")
        print(f"   Liquidity: {details['liquidity']}")
    else:
        print("⏸️  TRADING PAUSED")
        print(f"   Reasons:")
        for reason in details['reasons']:
            print(f"   • {reason}")
        
        # Find next window
        next_time, next_status = filter.get_next_trading_window()
        if next_time:
            hours_until = (next_time - datetime.now(timezone.utc)).total_seconds() / 3600
            print(f"\n⏰ Next trading window:")
            print(f"   In {hours_until:.1f} hours ({next_time.strftime('%Y-%m-%d %H:%M UTC')})")
            print(f"   {next_status}")
    
    if details['warnings']:
        print(f"\n⚠️  Warnings:")
        for warning in details['warnings']:
            print(f"   • {warning}")
    
    print("\n" + "="*70)
    
    # Show recommended hours
    print("\n📅 RECOMMENDED TRADING HOURS (UTC):")
    print("   • 08:00-16:00 (London Session) - HIGH liquidity")
    print("   • 13:00-21:00 (New York Session) - HIGH liquidity")
    print("   • 13:00-16:00 (London+NY Overlap) - HIGHEST liquidity")
    print("="*70)
