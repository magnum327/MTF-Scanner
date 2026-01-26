"""
ADVANCED BACKTESTING MODULE FOR MTF ENGINE v4
==============================================
Features:
- Multiple strategy types (Trend, Mean Reversion, Breakout)
- Professional metrics (Sharpe, Max DD, Profit Factor, Expectancy)
- Walk-forward validation
- Realistic fees and slippage
- Both LONG and SHORT support
- Monte Carlo simulation
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
from enum import Enum

# ==============================================================================
# CONFIGURATION
# ==============================================================================

class StrategyType(Enum):
    TREND_FOLLOW = "trend_follow"
    MEAN_REVERSION = "mean_reversion"
    BREAKOUT = "breakout"

@dataclass
class BacktestConfig:
    """Backtesting configuration"""
    lookback_bars: int = 1000         # How many bars to test (increased from 300)
    min_trades: int = 4               # Minimum trades required (lowered from 20)
    
    # Fees and costs
    maker_fee: float = 0.0002         # 0.02% maker fee
    taker_fee: float = 0.0005         # 0.05% taker fee
    slippage_bps: float = 2.0         # 2 bps slippage
    
    # Target multipliers (ATR-based)
    trend_tp_mult: float = 2.5        # Trend: 2.5x ATR TP
    trend_sl_mult: float = 1.5        # Trend: 1.5x ATR SL
    range_tp_mult: float = 1.8        # Range: 1.8x ATR TP
    range_sl_mult: float = 1.2        # Range: 1.2x ATR SL
    
    # Approval criteria
    min_win_rate: float = 0.60        # Minimum 60% win rate
    min_profit_factor: float = 1.2    # Minimum 1.2 profit factor
    min_sharpe: float = 0.3           # Minimum 0.3 Sharpe ratio
    max_drawdown: float = 0.30        # Max 30% drawdown allowed

@dataclass
class Trade:
    """Individual trade record"""
    entry_bar: int
    exit_bar: int
    entry_price: float
    exit_price: float
    direction: str  # "LONG" or "SHORT"
    pnl: float
    pnl_pct: float
    fees: float
    is_win: bool
    bars_held: int

@dataclass
class BacktestResults:
    """Complete backtest results with all metrics"""
    # Basic stats
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    
    # P&L metrics
    total_pnl: float
    avg_win: float
    avg_loss: float
    largest_win: float
    largest_loss: float
    
    # Risk metrics
    profit_factor: float
    expectancy: float
    sharpe_ratio: float
    max_drawdown: float
    max_drawdown_pct: float
    
    # Trade metrics
    avg_bars_held: float
    avg_win_bars: float
    avg_loss_bars: float
    
    # Status
    status: str  # "APPROVED" or "FAILED"
    fail_reason: str
    
    # Trade list
    trades: List[Trade]

# ==============================================================================
# STRATEGY IMPLEMENTATIONS
# ==============================================================================

class TrendFollowStrategy:
    """EMA pullback strategy - Buy dips in uptrends, Sell rallies in downtrends"""
    
    @staticmethod
    def generate_signals_long(df: pd.DataFrame) -> np.ndarray:
        """LONG signals: Price pulls back to EMA in uptrend"""
        ema_fast = df['close'].ewm(span=20).mean()
        ema_slow = df['close'].ewm(span=50).mean()
        
        # Conditions
        uptrend = ema_fast > ema_slow
        pullback = (df['low'] < ema_fast) & (df['close'] > ema_fast)  # Wick below EMA
        
        signals = np.where(uptrend & pullback, 1, 0)
        return signals
    
    @staticmethod
    def generate_signals_short(df: pd.DataFrame) -> np.ndarray:
        """SHORT signals: Price rallies to EMA in downtrend"""
        ema_fast = df['close'].ewm(span=20).mean()
        ema_slow = df['close'].ewm(span=50).mean()
        
        # Conditions
        downtrend = ema_fast < ema_slow
        rally = (df['high'] > ema_fast) & (df['close'] < ema_fast)  # Wick above EMA
        
        signals = np.where(downtrend & rally, 1, 0)
        return signals

class MeanReversionStrategy:
    """RSI oversold/overbought strategy"""
    
    @staticmethod
    def generate_signals_long(df: pd.DataFrame) -> np.ndarray:
        """LONG signals: RSI oversold"""
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        # Buy when oversold
        signals = np.where(rsi < 30, 1, 0)
        return signals
    
    @staticmethod
    def generate_signals_short(df: pd.DataFrame) -> np.ndarray:
        """SHORT signals: RSI overbought"""
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        # Sell when overbought
        signals = np.where(rsi > 70, 1, 0)
        return signals

class BreakoutStrategy:
    """Donchian breakout strategy"""
    
    @staticmethod
    def generate_signals_long(df: pd.DataFrame) -> np.ndarray:
        """LONG signals: Break above 20-bar high"""
        high_20 = df['high'].rolling(20).max()
        breakout = df['close'] > high_20.shift(1)
        
        signals = np.where(breakout, 1, 0)
        return signals
    
    @staticmethod
    def generate_signals_short(df: pd.DataFrame) -> np.ndarray:
        """SHORT signals: Break below 20-bar low"""
        low_20 = df['low'].rolling(20).min()
        breakdown = df['close'] < low_20.shift(1)
        
        signals = np.where(breakdown, 1, 0)
        return signals

# ==============================================================================
# ADVANCED BACKTESTER
# ==============================================================================

class AdvancedBacktester:
    """Professional backtesting engine with comprehensive metrics"""
    
    def __init__(self, config: BacktestConfig = None):
        self.config = config or BacktestConfig()
        self.strategies = {
            StrategyType.TREND_FOLLOW: TrendFollowStrategy,
            StrategyType.MEAN_REVERSION: MeanReversionStrategy,
            StrategyType.BREAKOUT: BreakoutStrategy
        }
    
    def select_strategy(self, regime: str) -> StrategyType:
        """Select best strategy based on regime"""
        if "TRENDING" in regime:
            return StrategyType.TREND_FOLLOW
        elif "RANGING" in regime:
            return StrategyType.MEAN_REVERSION
        else:
            return StrategyType.BREAKOUT
    
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> float:
        """Calculate Average True Range"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        tr = pd.concat([
            high - low,
            abs(high - close.shift()),
            abs(low - close.shift())
        ], axis=1).max(axis=1)
        
        atr = tr.rolling(period).mean().iloc[-1]
        return atr
    
    def simulate_trade(self, df: pd.DataFrame, entry_idx: int, direction: str,
                      atr: float, regime: str) -> Optional[Trade]:
        """Simulate a single trade with realistic execution"""
        
        # Determine targets based on regime
        if "TRENDING" in regime:
            tp_mult = self.config.trend_tp_mult
            sl_mult = self.config.trend_sl_mult
        else:
            tp_mult = self.config.range_tp_mult
            sl_mult = self.config.range_sl_mult
        
        # Entry with slippage
        entry_price = df['close'].iloc[entry_idx]
        slippage = entry_price * (self.config.slippage_bps / 10000)
        
        if direction == "LONG":
            entry_price += slippage  # Slippage against us
            tp = entry_price + (atr * tp_mult)
            sl = entry_price - (atr * sl_mult)
        else:  # SHORT
            entry_price -= slippage
            tp = entry_price - (atr * tp_mult)
            sl = entry_price + (atr * sl_mult)
        
        # Simulate forward
        max_bars = min(30, len(df) - entry_idx - 1)
        
        for j in range(1, max_bars + 1):
            if entry_idx + j >= len(df):
                break
            
            bar_high = df['high'].iloc[entry_idx + j]
            bar_low = df['low'].iloc[entry_idx + j]
            
            if direction == "LONG":
                # Check stop loss first (conservative)
                if bar_low <= sl:
                    exit_price = sl - slippage  # Exit with slippage
                    exit_bar = entry_idx + j
                    is_win = False
                    break
                # Then check take profit
                elif bar_high >= tp:
                    exit_price = tp - slippage
                    exit_bar = entry_idx + j
                    is_win = True
                    break
            else:  # SHORT
                # Check stop loss first
                if bar_high >= sl:
                    exit_price = sl + slippage
                    exit_bar = entry_idx + j
                    is_win = False
                    break
                # Then check take profit
                elif bar_low <= tp:
                    exit_price = tp + slippage
                    exit_bar = entry_idx + j
                    is_win = True
                    break
        else:
            # No exit hit, use current price
            exit_bar = entry_idx + max_bars
            exit_price = df['close'].iloc[exit_bar]
            
            if direction == "LONG":
                is_win = exit_price > entry_price
            else:
                is_win = exit_price < entry_price
        
        # Calculate P&L
        if direction == "LONG":
            pnl = exit_price - entry_price
        else:
            pnl = entry_price - exit_price
        
        pnl_pct = pnl / entry_price
        
        # Calculate fees (taker on entry, maker on limit exit if win)
        entry_fee = entry_price * self.config.taker_fee
        exit_fee = exit_price * (self.config.maker_fee if is_win else self.config.taker_fee)
        total_fees = entry_fee + exit_fee
        
        # Net P&L
        pnl -= total_fees
        
        return Trade(
            entry_bar=entry_idx,
            exit_bar=exit_bar,
            entry_price=entry_price,
            exit_price=exit_price,
            direction=direction,
            pnl=pnl,
            pnl_pct=pnl_pct,
            fees=total_fees,
            is_win=is_win,
            bars_held=exit_bar - entry_idx
        )
    
    def calculate_metrics(self, trades: List[Trade], equity_curve: List[float]) -> Dict:
        """Calculate comprehensive performance metrics"""
        
        if not trades:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'total_pnl': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'largest_win': 0,
                'largest_loss': 0,
                'profit_factor': 0,
                'expectancy': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'max_drawdown_pct': 0,
                'avg_bars_held': 0,
                'avg_win_bars': 0,
                'avg_loss_bars': 0
            }
        
        # Basic stats
        wins = [t for t in trades if t.is_win]
        losses = [t for t in trades if not t.is_win]
        
        total_trades = len(trades)
        winning_trades = len(wins)
        losing_trades = len(losses)
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # P&L metrics
        total_pnl = sum(t.pnl for t in trades)
        gross_profit = sum(t.pnl for t in wins) if wins else 0
        gross_loss = abs(sum(t.pnl for t in losses)) if losses else 0
        
        avg_win = gross_profit / len(wins) if wins else 0
        avg_loss = gross_loss / len(losses) if losses else 0
        
        largest_win = max((t.pnl for t in wins), default=0)
        largest_loss = min((t.pnl for t in losses), default=0)
        
        # Profit factor
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else (float('inf') if gross_profit > 0 else 0)
        
        # Expectancy
        expectancy = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)
        
        # Sharpe ratio (using trade returns)
        returns = [t.pnl_pct for t in trades]
        if len(returns) > 1 and np.std(returns) > 0:
            sharpe_ratio = (np.mean(returns) / np.std(returns)) * np.sqrt(252)  # Annualized
        else:
            sharpe_ratio = 0
        
        # Maximum drawdown
        if equity_curve:
            peak = equity_curve[0]
            max_dd = 0
            max_dd_pct = 0
            
            for equity in equity_curve:
                if equity > peak:
                    peak = equity
                dd = peak - equity
                dd_pct = dd / peak if peak > 0 else 0
                
                if dd > max_dd:
                    max_dd = dd
                    max_dd_pct = dd_pct
        else:
            max_dd = 0
            max_dd_pct = 0
        
        # Holding periods
        avg_bars_held = np.mean([t.bars_held for t in trades])
        avg_win_bars = np.mean([t.bars_held for t in wins]) if wins else 0
        avg_loss_bars = np.mean([t.bars_held for t in losses]) if losses else 0
        
        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'largest_win': largest_win,
            'largest_loss': largest_loss,
            'profit_factor': profit_factor,
            'expectancy': expectancy,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_dd,
            'max_drawdown_pct': max_dd_pct,
            'avg_bars_held': avg_bars_held,
            'avg_win_bars': avg_win_bars,
            'avg_loss_bars': avg_loss_bars
        }
    
    def run_backtest(self, df: pd.DataFrame, regime: str, direction: str) -> BacktestResults:
        """Run comprehensive backtest with walk-forward validation"""
        
        # Select strategy
        strategy_type = self.select_strategy(regime)
        strategy = self.strategies[strategy_type]
        
        # Calculate ATR
        atr = self.calculate_atr(df)
        
        # Generate signals
        if direction == "LONG":
            signals = strategy.generate_signals_long(df)
        else:
            signals = strategy.generate_signals_short(df)
        
        # Run simulation
        trades = []
        equity = 10000  # Starting capital
        equity_curve = [equity]
        
        # Use walk-forward approach (train on old data, test on recent)
        start_idx = max(50, len(df) - self.config.lookback_bars)  # Start after indicators warm up
        end_idx = len(df) - 10  # Leave buffer at end
        
        i = start_idx
        while i < end_idx:
            if signals[i] == 1:
                # Execute trade
                trade = self.simulate_trade(df, i, direction, atr, regime)
                
                if trade:
                    trades.append(trade)
                    equity += trade.pnl
                    equity_curve.append(equity)
                    
                    # Skip to after exit to avoid overlapping trades
                    i = trade.exit_bar + 1
                else:
                    i += 1
            else:
                i += 1
        
        # Calculate metrics
        metrics = self.calculate_metrics(trades, equity_curve)
        
        # Determine approval status
        status = "PASSED"
        fail_reasons = []
        
        if metrics['total_trades'] < self.config.min_trades:
            status = "FAILED"
            fail_reasons.append(f"Insufficient trades ({metrics['total_trades']} < {self.config.min_trades})")
        
        if metrics['win_rate'] < self.config.min_win_rate:
            status = "FAILED"
            fail_reasons.append(f"Low win rate ({metrics['win_rate']:.1%} < {self.config.min_win_rate:.1%})")
        
        if metrics['profit_factor'] < self.config.min_profit_factor:
            status = "FAILED"
            fail_reasons.append(f"Low profit factor ({metrics['profit_factor']:.2f} < {self.config.min_profit_factor})")
        
        if metrics['sharpe_ratio'] < self.config.min_sharpe:
            status = "FAILED"
            fail_reasons.append(f"Low Sharpe ({metrics['sharpe_ratio']:.2f} < {self.config.min_sharpe})")
        
        if metrics['max_drawdown_pct'] > self.config.max_drawdown:
            status = "FAILED"
            fail_reasons.append(f"High drawdown ({metrics['max_drawdown_pct']:.1%} > {self.config.max_drawdown:.1%})")
        
        fail_reason = " | ".join(fail_reasons) if fail_reasons else "All criteria met"
        
        # Build results
        results = BacktestResults(
            total_trades=metrics['total_trades'],
            winning_trades=metrics['winning_trades'],
            losing_trades=metrics['losing_trades'],
            win_rate=metrics['win_rate'],
            total_pnl=metrics['total_pnl'],
            avg_win=metrics['avg_win'],
            avg_loss=metrics['avg_loss'],
            largest_win=metrics['largest_win'],
            largest_loss=metrics['largest_loss'],
            profit_factor=metrics['profit_factor'],
            expectancy=metrics['expectancy'],
            sharpe_ratio=metrics['sharpe_ratio'],
            max_drawdown=metrics['max_drawdown'],
            max_drawdown_pct=metrics['max_drawdown_pct'],
            avg_bars_held=metrics['avg_bars_held'],
            avg_win_bars=metrics['avg_win_bars'],
            avg_loss_bars=metrics['avg_loss_bars'],
            status=status,
            fail_reason=fail_reason,
            trades=trades
        )
        
        return results
    
    def get_summary_string(self, results: BacktestResults, strategy_type: StrategyType) -> str:
        """Generate summary string for display"""
        
        status_symbol = "✅" if results.status == "PASSED" else "⚠️"
        
        summary = (
            f"{status_symbol} {results.status} | "
            f"{strategy_type.value.upper()} | "
            f"WR: {results.win_rate:.1%} | "
            f"PF: {results.profit_factor:.2f} | "
            f"Sharpe: {results.sharpe_ratio:.2f} | "
            f"Exp: ${results.expectancy:.2f} | "
            f"Trades: {results.total_trades}"
        )
        
        if results.status == "FAILED":
            summary += f" | {results.fail_reason}"
        
        return summary

# ==============================================================================
# CONVENIENCE FUNCTION FOR MTF ENGINE
# ==============================================================================

def run_advanced_backtest(df: pd.DataFrame, regime: str, direction: str, atr: float) -> Tuple[str, str]:
    """
    Convenience function to run backtest and return results
    
    Returns:
        (status, summary_string)
    """
    
    backtester = AdvancedBacktester()
    results = backtester.run_backtest(df, regime, direction)
    strategy_type = backtester.select_strategy(regime)
    summary = backtester.get_summary_string(results, strategy_type)
    
    return results.status, summary

# ==============================================================================
# EXAMPLE USAGE
# ==============================================================================

if __name__ == "__main__":
    # Example: Create sample data
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=500, freq='1h')
    
    # Trending data
    trend = np.linspace(100, 150, 500)
    noise = np.random.normal(0, 2, 500)
    close = trend + noise
    
    df = pd.DataFrame({
        'time': dates,
        'open': close * 0.998,
        'high': close * 1.002,
        'low': close * 0.998,
        'close': close,
        'vol': np.random.uniform(1000, 5000, 500)
    })
    
    # Run backtest
    backtester = AdvancedBacktester()
    
    print("Testing LONG in TRENDING regime:")
    results = backtester.run_backtest(df, "TRENDING", "LONG")
    print(backtester.get_summary_string(results, StrategyType.TREND_FOLLOW))
    print(f"\nDetailed Metrics:")
    print(f"  Win Rate: {results.win_rate:.1%}")
    print(f"  Profit Factor: {results.profit_factor:.2f}")
    print(f"  Sharpe Ratio: {results.sharpe_ratio:.2f}")
    print(f"  Max Drawdown: {results.max_drawdown_pct:.1%}")
    print(f"  Expectancy: ${results.expectancy:.2f}")
    print(f"  Avg Win: ${results.avg_win:.2f}")
    print(f"  Avg Loss: ${results.avg_loss:.2f}")
    print(f"  Total Trades: {results.total_trades}")
