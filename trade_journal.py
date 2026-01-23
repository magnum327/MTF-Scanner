"""
TRADE JOURNAL MODULE FOR MTF ENGINE v4
=======================================
Features:
- SQLite database for permanent storage
- Signal logging (every signal found)
- Trade logging (actual trades taken)
- Performance analytics
- Win rate, profit factor, expectancy tracking
- Trade review and note-taking
- Export to CSV for analysis

Tracks EVERYTHING for continuous improvement
"""

import sqlite3
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import pandas as pd

# ==============================================================================
# DATA CLASSES
# ==============================================================================

@dataclass
class SignalRecord:
    """Record of a signal found by scanner"""
    timestamp: str
    ticker: str
    direction: str
    score: float
    entry: float
    sl: float
    tp1: float
    tp2: float
    regime: str
    backtest_summary: str
    components: Dict
    traded: bool = False

@dataclass
class TradeRecord:
    """Record of an actual trade taken"""
    signal_id: int
    entry_time: str
    exit_time: Optional[str]
    entry_price: float
    exit_price: Optional[float]
    size: float
    direction: str
    pnl: Optional[float]
    pnl_pct: Optional[float]
    fees: float
    outcome: Optional[str]  # WIN, LOSS, BREAKEVEN
    exit_reason: Optional[str]
    notes: str
    status: str  # OPEN, CLOSED

# ==============================================================================
# TRADE JOURNAL
# ==============================================================================

class TradeJournal:
    """Complete trade journal with SQLite backend"""
    
    def __init__(self, db_path: str = "mtf_journal.db"):
        self.db_path = db_path
        # FIX: check_same_thread=False is crucial for Flask/Multi-threading
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Return dict-like rows
        self.create_tables()
    
    def create_tables(self):
        """Create database schema"""
        
        # Signals table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                ticker TEXT NOT NULL,
                direction TEXT NOT NULL,
                score REAL NOT NULL,
                entry REAL NOT NULL,
                sl REAL NOT NULL,
                tp1 REAL NOT NULL,
                tp2 REAL NOT NULL,
                regime TEXT,
                backtest_summary TEXT,
                components TEXT,
                alpha_status TEXT,
                orderflow_status TEXT,
                structure_info TEXT,
                sentiment_score REAL,
                traded BOOLEAN DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Trades table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_id INTEGER,
                entry_time TEXT NOT NULL,
                exit_time TEXT,
                entry_price REAL NOT NULL,
                exit_price REAL,
                size REAL NOT NULL,
                direction TEXT NOT NULL,
                pnl REAL,
                pnl_pct REAL,
                fees REAL DEFAULT 0,
                outcome TEXT,
                exit_reason TEXT,
                notes TEXT,
                status TEXT DEFAULT 'OPEN',
                r_multiple REAL,
                bars_held INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(signal_id) REFERENCES signals(id)
            )
        """)
        
        # Performance snapshots table (daily/weekly summaries)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS performance_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_date TEXT NOT NULL,
                period_type TEXT NOT NULL,
                total_trades INTEGER,
                winning_trades INTEGER,
                losing_trades INTEGER,
                win_rate REAL,
                total_pnl REAL,
                avg_win REAL,
                avg_loss REAL,
                profit_factor REAL,
                expectancy REAL,
                max_drawdown REAL,
                sharpe_ratio REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for faster queries
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_signals_timestamp 
            ON signals(timestamp)
        """)
        
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_signals_ticker 
            ON signals(ticker)
        """)
        
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_status 
            ON trades(status)
        """)
        
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_outcome 
            ON trades(outcome)
        """)
        
        self.conn.commit()
    
    # ==========================================================================
    # SIGNAL LOGGING
    # ==========================================================================
    
    def log_signal(self, signal: Dict) -> int:
        """
        Log a signal found by the scanner
        
        Returns:
            signal_id for tracking
        """
        
        cursor = self.conn.execute("""
            INSERT INTO signals (
                timestamp, ticker, direction, score,
                entry, sl, tp1, tp2, regime,
                backtest_summary, components,
                alpha_status, orderflow_status, structure_info,
                sentiment_score
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            signal['ticker'],
            signal['direction'],
            signal['score'],
            signal['exec']['entry'],
            signal['exec']['sl'],
            signal['fib']['tp1'],
            signal['fib']['tp2'],
            signal['regime'],
            signal['backtest'],
            json.dumps(signal['components']),
            signal['alpha']['status'],
            signal['ob']['status'],
            json.dumps(signal['structure']),
            signal['sentiment']['score']
        ))
        
        self.conn.commit()
        return cursor.lastrowid
    
    def mark_signal_traded(self, signal_id: int):
        """Mark a signal as traded"""
        
        self.conn.execute("""
            UPDATE signals SET traded = 1 WHERE id = ?
        """, (signal_id,))
        
        self.conn.commit()
    
    def get_signal(self, signal_id: int) -> Optional[Dict]:
        """Retrieve signal by ID"""
        
        row = self.conn.execute("""
            SELECT * FROM signals WHERE id = ?
        """, (signal_id,)).fetchone()
        
        if row:
            return dict(row)
        return None
    
    def get_recent_signals(self, hours: int = 24, traded_only: bool = False) -> List[Dict]:
        """Get signals from last N hours"""
        
        cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        query = "SELECT * FROM signals WHERE timestamp > ?"
        params = [cutoff]
        
        if traded_only:
            query += " AND traded = 1"
        
        query += " ORDER BY timestamp DESC"
        
        rows = self.conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    
    # ==========================================================================
    # TRADE LOGGING
    # ==========================================================================
    
    def open_trade(self, signal_id: int, entry_price: float, size: float, 
                   direction: str, notes: str = "") -> int:
        """
        Open a new trade
        
        Returns:
            trade_id
        """
        
        cursor = self.conn.execute("""
            INSERT INTO trades (
                signal_id, entry_time, entry_price, size, direction, notes, status
            ) VALUES (?, ?, ?, ?, ?, ?, 'OPEN')
        """, (
            signal_id,
            datetime.now().isoformat(),
            entry_price,
            size,
            direction,
            notes
        ))
        
        # Mark signal as traded
        self.mark_signal_traded(signal_id)
        
        self.conn.commit()
        return cursor.lastrowid
    
    def close_trade(self, trade_id: int, exit_price: float, exit_reason: str,
                    fees: float = 0, notes: str = ""):
        """Close an existing trade"""
        
        # Get trade info
        trade = self.conn.execute("""
            SELECT * FROM trades WHERE id = ?
        """, (trade_id,)).fetchone()
        
        if not trade:
            raise ValueError(f"Trade {trade_id} not found")
        
        # Calculate P&L
        entry = trade['entry_price']
        size = trade['size']
        direction = trade['direction']
        
        if direction == "LONG":
            pnl = (exit_price - entry) * size
        else:  # SHORT
            pnl = (entry - exit_price) * size
        
        pnl -= fees
        pnl_pct = pnl / (entry * size)
        
        # Determine outcome
        if pnl > 0:
            outcome = "WIN"
        elif pnl < 0:
            outcome = "LOSS"
        else:
            outcome = "BREAKEVEN"
        
        # Calculate R-multiple (risk-reward)
        signal = self.get_signal(trade['signal_id'])
        if signal:
            risk = abs(signal['entry'] - signal['sl']) * size
            r_multiple = pnl / risk if risk > 0 else 0
        else:
            r_multiple = None
        
        # Calculate bars held (simplified - would need actual bar tracking)
        entry_time = datetime.fromisoformat(trade['entry_time'])
        exit_time = datetime.now()
        hours_held = (exit_time - entry_time).total_seconds() / 3600
        bars_held = int(hours_held)  # Approximate
        
        # Update trade
        self.conn.execute("""
            UPDATE trades SET
                exit_time = ?,
                exit_price = ?,
                pnl = ?,
                pnl_pct = ?,
                fees = ?,
                outcome = ?,
                exit_reason = ?,
                notes = notes || ? || ?,
                status = 'CLOSED',
                r_multiple = ?,
                bars_held = ?
            WHERE id = ?
        """, (
            exit_time.isoformat(),
            exit_price,
            pnl,
            pnl_pct,
            fees,
            outcome,
            exit_reason,
            '\n' if trade['notes'] else '',
            notes,
            r_multiple,
            bars_held,
            trade_id
        ))
        
        self.conn.commit()
    
    def get_open_trades(self) -> List[Dict]:
        """Get all open trades"""
        
        rows = self.conn.execute("""
            SELECT t.*, s.ticker, s.direction as signal_direction
            FROM trades t
            LEFT JOIN signals s ON t.signal_id = s.id
            WHERE t.status = 'OPEN'
            ORDER BY t.entry_time DESC
        """).fetchall()
        
        return [dict(row) for row in rows]
    
    def get_trade_history(self, days: int = 30, ticker: str = None) -> List[Dict]:
        """Get closed trades from last N days"""
        
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        query = """
            SELECT t.*, s.ticker, s.score, s.regime
            FROM trades t
            LEFT JOIN signals s ON t.signal_id = s.id
            WHERE t.status = 'CLOSED' AND t.entry_time > ?
        """
        params = [cutoff]
        
        if ticker:
            query += " AND s.ticker = ?"
            params.append(ticker)
        
        query += " ORDER BY t.exit_time DESC"
        
        rows = self.conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    
    # ==========================================================================
    # PERFORMANCE ANALYTICS
    # ==========================================================================
    
    def calculate_performance(self, days: int = 30, ticker: str = None) -> Dict:
        """Calculate comprehensive performance metrics"""
        
        trades = self.get_trade_history(days, ticker)
        
        if not trades:
            return {
                'period_days': days,
                'total_trades': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'expectancy': 0,
                'message': 'No trades in period'
            }
        
        # Basic stats
        total_trades = len(trades)
        wins = [t for t in trades if t['outcome'] == 'WIN']
        losses = [t for t in trades if t['outcome'] == 'LOSS']
        
        winning_trades = len(wins)
        losing_trades = len(losses)
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # P&L stats
        total_pnl = sum(t['pnl'] for t in trades)
        gross_profit = sum(t['pnl'] for t in wins) if wins else 0
        gross_loss = abs(sum(t['pnl'] for t in losses)) if losses else 0
        
        avg_win = gross_profit / len(wins) if wins else 0
        avg_loss = gross_loss / len(losses) if losses else 0
        
        largest_win = max((t['pnl'] for t in wins), default=0)
        largest_loss = min((t['pnl'] for t in losses), default=0)
        
        # Profit factor
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else (float('inf') if gross_profit > 0 else 0)
        
        # Expectancy
        expectancy = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)
        
        # R-multiples
        r_multiples = [t['r_multiple'] for t in trades if t['r_multiple'] is not None]
        avg_r = sum(r_multiples) / len(r_multiples) if r_multiples else 0
        
        # Holding periods
        avg_bars_held = sum(t['bars_held'] for t in trades if t['bars_held']) / len(trades) if trades else 0
        
        # Consecutive stats
        consecutive_wins = 0
        consecutive_losses = 0
        max_consecutive_wins = 0
        max_consecutive_losses = 0
        
        for trade in sorted(trades, key=lambda x: x['exit_time']):
            if trade['outcome'] == 'WIN':
                consecutive_wins += 1
                consecutive_losses = 0
                max_consecutive_wins = max(max_consecutive_wins, consecutive_wins)
            elif trade['outcome'] == 'LOSS':
                consecutive_losses += 1
                consecutive_wins = 0
                max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
        
        # Calculate drawdown
        equity_curve = []
        running_total = 0
        for trade in sorted(trades, key=lambda x: x['exit_time']):
            running_total += trade['pnl']
            equity_curve.append(running_total)
        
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
        
        # Sharpe ratio (simplified - using trade returns)
        if len(trades) > 1:
            returns = [t['pnl_pct'] for t in trades]
            import numpy as np
            if np.std(returns) > 0:
                sharpe = (np.mean(returns) / np.std(returns)) * np.sqrt(252)
            else:
                sharpe = 0
        else:
            sharpe = 0
        
        return {
            'period_days': days,
            'ticker_filter': ticker,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'largest_win': largest_win,
            'largest_loss': largest_loss,
            'profit_factor': profit_factor,
            'expectancy': expectancy,
            'avg_r_multiple': avg_r,
            'avg_bars_held': avg_bars_held,
            'max_consecutive_wins': max_consecutive_wins,
            'max_consecutive_losses': max_consecutive_losses,
            'max_drawdown': max_dd,
            'max_drawdown_pct': max_dd_pct,
            'sharpe_ratio': sharpe
        }
    
    def save_performance_snapshot(self, period_type: str = "DAILY"):
        """Save current performance as snapshot"""
        
        stats = self.calculate_performance(days=30)
        
        self.conn.execute("""
            INSERT INTO performance_snapshots (
                snapshot_date, period_type, total_trades, winning_trades,
                losing_trades, win_rate, total_pnl, avg_win, avg_loss,
                profit_factor, expectancy, max_drawdown, sharpe_ratio
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().date().isoformat(),
            period_type,
            stats['total_trades'],
            stats['winning_trades'],
            stats['losing_trades'],
            stats['win_rate'],
            stats['total_pnl'],
            stats['avg_win'],
            stats['avg_loss'],
            stats['profit_factor'],
            stats['expectancy'],
            stats['max_drawdown'],
            stats['sharpe_ratio']
        ))
        
        self.conn.commit()
    
    # ==========================================================================
    # REPORTING
    # ==========================================================================
    
    def generate_performance_report(self, days: int = 30, show_details: bool = False):
        """Generate formatted performance report"""
        
        stats = self.calculate_performance(days)
        
        print("\n" + "="*70)
        print(f"📊 PERFORMANCE REPORT - Last {days} Days")
        print("="*70)
        
        if stats['total_trades'] == 0:
            print("\n   No trades in this period\n")
            print("="*70)
            return
        
        # Overview
        print(f"\n📈 OVERVIEW")
        print(f"   Total Trades:     {stats['total_trades']}")
        print(f"   Winning Trades:   {stats['winning_trades']} ({stats['win_rate']:.1%})")
        print(f"   Losing Trades:    {stats['losing_trades']}")
        print(f"   Total P&L:        ${stats['total_pnl']:.2f}")
        
        # Performance metrics
        print(f"\n💰 PERFORMANCE METRICS")
        print(f"   Profit Factor:    {stats['profit_factor']:.2f}")
        print(f"   Expectancy:       ${stats['expectancy']:.2f} per trade")
        print(f"   Avg R-Multiple:   {stats['avg_r_multiple']:.2f}R")
        print(f"   Sharpe Ratio:     {stats['sharpe_ratio']:.2f}")
        
        # Win/Loss analysis
        print(f"\n📊 WIN/LOSS ANALYSIS")
        print(f"   Average Win:      ${stats['avg_win']:.2f}")
        print(f"   Average Loss:     ${stats['avg_loss']:.2f}")
        print(f"   Largest Win:      ${stats['largest_win']:.2f}")
        print(f"   Largest Loss:     ${stats['largest_loss']:.2f}")
        
        # Risk metrics
        print(f"\n⚠️  RISK METRICS")
        print(f"   Max Drawdown:     ${stats['max_drawdown']:.2f} ({stats['max_drawdown_pct']:.1%})")
        print(f"   Max Win Streak:   {stats['max_consecutive_wins']}")
        print(f"   Max Loss Streak:  {stats['max_consecutive_losses']}")
        
        # Trade characteristics
        print(f"\n⏱️  TRADE CHARACTERISTICS")
        print(f"   Avg Hold Time:    {stats['avg_bars_held']:.1f} bars")
        
        print("\n" + "="*70)
        
        # Show recent trades if requested
        if show_details:
            print(f"\n📋 RECENT TRADES")
            trades = self.get_trade_history(days)[:10]  # Last 10 trades
            
            for trade in trades:
                outcome_emoji = "✅" if trade['outcome'] == "WIN" else "❌"
                print(f"\n   {outcome_emoji} {trade['ticker']} {trade['direction']}")
                print(f"      Entry:  ${trade['entry_price']:.2f}")
                print(f"      Exit:   ${trade['exit_price']:.2f}")
                print(f"      P&L:    ${trade['pnl']:.2f} ({trade['pnl_pct']:.2%})")
                print(f"      Reason: {trade['exit_reason']}")
            
            print("\n" + "="*70)
    
    def export_to_csv(self, filename: str = "trade_history.csv", days: int = 30):
        """Export trade history to CSV"""
        
        trades = self.get_trade_history(days)
        
        if not trades:
            print("No trades to export")
            return
        
        df = pd.DataFrame(trades)
        df.to_csv(filename, index=False)
        print(f"✅ Exported {len(trades)} trades to {filename}")
    
    def close(self):
        """Close database connection"""
        self.conn.close()

# ==============================================================================
# CONVENIENCE FUNCTIONS
# ==============================================================================

def create_journal(db_path: str = "mtf_journal.db") -> TradeJournal:
    """Create or open trade journal"""
    return TradeJournal(db_path)

# ==============================================================================
# EXAMPLE USAGE
# ==============================================================================

if __name__ == "__main__":
    # Create journal
    journal = TradeJournal("test_journal.db")
    
    print("="*70)
    print("TRADE JOURNAL - EXAMPLE")
    print("="*70)
    
    # Example: Log a signal
    example_signal = {
        'ticker': 'BTC/USDT',
        'direction': 'LONG',
        'score': 85.5,
        'exec': {'entry': 50000, 'sl': 49000},
        'fib': {'tp1': 51500, 'tp2': 52000},
        'regime': 'TRENDING',
        'backtest': '✅ APPROVED | WR: 52%',
        'components': {'alpha': 100, 'momentum': 80},
        'alpha': {'status': 'TRUE ALPHA'},
        'ob': {'status': 'BUY WALL'},
        'structure': {'msb_bull': 'HH'},
        'sentiment': {'score': 0.65}
    }
    
    signal_id = journal.log_signal(example_signal)
    print(f"\n✅ Signal logged (ID: {signal_id})")
    
    # Example: Open trade
    trade_id = journal.open_trade(
        signal_id=signal_id,
        entry_price=50050,
        size=0.1,
        direction='LONG',
        notes="Perfect setup, strong momentum"
    )
    print(f"✅ Trade opened (ID: {trade_id})")
    
    # Example: Close trade
    journal.close_trade(
        trade_id=trade_id,
        exit_price=51500,
        exit_reason="TP1 Hit",
        fees=5.00,
        notes="Exited at resistance as planned"
    )
    print(f"✅ Trade closed\n")
    
    # Generate report
    journal.generate_performance_report(days=30, show_details=True)
    
    journal.close()