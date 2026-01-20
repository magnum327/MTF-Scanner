# MTF SCORING ENGINE v3.0 - CRITICAL FIXES
# 
# This file contains the FIXED sections of mtf_scoring_engine_v3.py
# Replace the corresponding sections in your engine with these fixes
#
# ISSUES FIXED:
# 1. SHORT signal detection (was broken - score <= 38 is too restrictive)
# 2. Threshold values (too high - missing good signals)
# 3. Quality multipliers (too harsh - over-penalizing)
# 4. Confidence levels (too strict)

# ============================================================================
# FIX #1: THRESHOLD CONSTANTS (Lines ~1093-1096)
# ============================================================================
# REPLACE THIS SECTION in your engine

class MTFScoringEngine:
    """Multi-Timeframe Weighted Scoring Engine with Enhanced Indicators"""
    
    # === FIXED THRESHOLDS ===
    # OLD VALUES (TOO RESTRICTIVE):
    # LONG_THRESHOLD = 62.0
    # SHORT_THRESHOLD = 62.0  # Inverted to 100-62=38, way too low!
    # STRONG_CONFIDENCE = 68.0
    # ELITE_CONFIDENCE = 76.0
    
    # NEW VALUES (REALISTIC):
    LONG_THRESHOLD = 55.0      # Score >= 55 = LONG (was 62)
    SHORT_THRESHOLD = 45.0     # Score <= 45 = SHORT (was 38 after inversion)
    STRONG_CONFIDENCE = 65.0   # Good signal (was 68)
    ELITE_CONFIDENCE = 72.0    # Excellent signal (was 76)
    
    # Indicator weights (keep these)
    INDICATOR_WEIGHTS = {
        'macd': 0.15,
        'stoch_rsi': 0.10,
        'volume': 0.12,
        'fib': 0.08,
        'adx': 0.10,
        'rsi': 0.13,
        'bollinger': 0.10,
        'ema_cross': 0.12,
        'support_resistance': 0.10
    }


# ============================================================================
# FIX #2: SIGNAL DIRECTION LOGIC (Lines ~1580-1586)
# ============================================================================
# REPLACE the analyze_timeframe section that determines direction

    @classmethod
    def analyze_timeframe(cls, df: pd.DataFrame, timeframe: Timeframe) -> TimeframeAnalysis:
        """Analyze a single timeframe with all indicators"""
        
        # ... (indicator calculation code stays the same) ...
        
        # === FIXED: Determine signal direction ===
        # OLD LOGIC (BROKEN):
        # if scores.total >= cls.LONG_THRESHOLD:
        #     direction = "LONG"
        # elif scores.total <= (100 - cls.SHORT_THRESHOLD):  # ← BUG! Inverts threshold
        #     direction = "SHORT"
        # else:
        #     direction = "NEUTRAL"
        
        # NEW LOGIC (CORRECT):
        if scores.total >= cls.LONG_THRESHOLD:
            direction = "LONG"
        elif scores.total <= cls.SHORT_THRESHOLD:
            direction = "SHORT"
        else:
            direction = "NEUTRAL"
        
        # ... (rest of method stays the same) ...


# ============================================================================
# FIX #3: QUALITY MULTIPLIERS (Lines ~2184-2215)
# ============================================================================
# REPLACE the quality checks section

    def analyze_token(self, symbol: str) -> Optional[TokenStrengthReport]:
        """Enhanced analysis with smart timeframe analysis"""
        
        # ... (earlier code stays the same until quality checks) ...
        
        # === FIXED: Quality checks (less harsh) ===
        quality_multiplier = 1.0
        
        if '4h' in timeframe_analyses:
            scores_4h = timeframe_analyses['4h'].scores
            
            if overall_direction == "LONG":
                # OLD: Too harsh (0.85 * 0.90 * 0.92 = 0.70 = 30% penalty!)
                # NEW: Gentler penalties
                if scores_4h.rsi_score < 35 and scores_4h.macd_score < 40:
                    quality_multiplier *= 0.92  # Was 0.85
                if scores_4h.rsi_score < 25:
                    quality_multiplier *= 0.95  # Was 0.90
                if '1h' in timeframe_analyses:
                    scores_1h = timeframe_analyses['1h'].scores
                    if scores_1h.rsi_score < 20:
                        quality_multiplier *= 0.96  # Was 0.92
            
            elif overall_direction == "SHORT":
                # OLD: Same harsh penalties
                # NEW: Symmetric with LONG, gentler
                if scores_4h.rsi_score > 65 and scores_4h.macd_score > 60:
                    quality_multiplier *= 0.92  # Was 0.85
                if scores_4h.rsi_score > 75:
                    quality_multiplier *= 0.95  # Was 0.90
                if '1h' in timeframe_analyses:
                    scores_1h = timeframe_analyses['1h'].scores
                    if scores_1h.rsi_score > 80:
                        quality_multiplier *= 0.96  # Was 0.92
        
        # Additional LONG quality check (also gentler)
        if overall_direction == "LONG":
            if '4h' in timeframe_analyses:
                s = timeframe_analyses['4h'].scores
                if s.macd_score < 20 and s.rsi_score < 20:
                    quality_multiplier *= 0.94  # Was 0.92
        
        # Additional SHORT quality check (new - didn't exist!)
        elif overall_direction == "SHORT":
            if '4h' in timeframe_analyses:
                s = timeframe_analyses['4h'].scores
                if s.macd_score > 80 and s.rsi_score > 80:
                    quality_multiplier *= 0.94  # New check for SHORT
        
        # ... (BTC divergence multiplier stays the same) ...
        
        # Calculate final score
        final_score = total_weighted_score * quality_multiplier * divergence_multiplier
        final_score = min(final_score, 100.0)
        
        # ... (rest stays the same) ...


# ============================================================================
# FIX #4: CONFIDENCE LEVEL DETERMINATION (Lines ~2236-2249)
# ============================================================================
# REPLACE the confidence level section

        # === FIXED: Determine confidence level (less strict) ===
        # OLD: Required 76+ for ELITE, 68+ for STRONG
        # NEW: Required 72+ for ELITE, 65+ for STRONG
        
        if final_score >= MTFScoringEngine.ELITE_CONFIDENCE:  # 72+ (was 76+)
            if confidence.indicator_consensus >= 60:
                confidence_level = "VERY HIGH"  # Was "ELITE"
            else:
                confidence_level = "HIGH"  # Was "STRONG"
        elif final_score >= MTFScoringEngine.STRONG_CONFIDENCE:  # 65+ (was 68+)
            if confidence.indicator_consensus >= 50:
                confidence_level = "HIGH"  # Was "STRONG"
            else:
                confidence_level = "MODERATE"
        elif final_score >= 55:  # Was 60
            confidence_level = "MODERATE"
        else:
            confidence_level = "LOW"  # Was "WEAK"


# ============================================================================
# SUMMARY OF CHANGES
# ============================================================================

"""
BEFORE (PROBLEMS):
==================
1. SHORT Detection:
   - Score needed to be <= 38 (100-62) → Too restrictive!
   - Most bearish setups score 20-45, so many missed
   
2. Thresholds:
   - LONG: >= 62 → Too high, missed 55-61 range
   - SHORT: <= 38 → Way too low
   - STRONG: >= 68 → Too high
   - ELITE: >= 76 → Too high
   
3. Quality Multipliers:
   - 0.85 * 0.90 * 0.92 = 0.70 = 30% penalty!
   - Too harsh, killed good signals
   
4. Confidence Levels:
   - "WEAK" sounds bad (changed to "LOW")
   - Thresholds too high

AFTER (SOLUTIONS):
==================
1. SHORT Detection:
   - Score <= 45 → Realistic cutoff
   - Catches bearish setups properly
   - Symmetric with LONG threshold
   
2. Thresholds:
   - LONG: >= 55 → Catches more good setups
   - SHORT: <= 45 → Actually works now!
   - STRONG: >= 65 → More accessible
   - ELITE: >= 72 → More realistic
   
3. Quality Multipliers:
   - 0.92 * 0.95 * 0.96 = 0.84 = 16% penalty
   - Much gentler, preserves good signals
   - Added SHORT quality check (was missing!)
   
4. Confidence Levels:
   - "VERY HIGH" / "HIGH" / "MODERATE" / "LOW"
   - Lower thresholds, more signals qualify

EXPECTED RESULTS:
=================
✅ SHORT signals now appear!
✅ More consistent signal detection
✅ Better score distribution (not all 68-72)
✅ Viable signals in 55-75 range
✅ Fewer false negatives
✅ Symmetric LONG/SHORT treatment
"""


# ============================================================================
# TESTING RECOMMENDATIONS
# ============================================================================

"""
After applying these fixes, you should see:

1. SHORT Signals:
   - Should appear regularly (20-40% of signals)
   - Look for bearish setups with scores 25-45
   - Check RSI > 60, MACD < 40 patterns

2. Score Distribution:
   - LONG signals: 55-85 range (was 62-75)
   - SHORT signals: 15-45 range (was none!)
   - More spread, less clustering
   
3. Signal Quality:
   - "HIGH" confidence more common (was rare)
   - "MODERATE" signals still viable (was too strict)
   - "LOW" signals can be filtered out
   
4. Overall Behavior:
   - More signals overall (~2x)
   - Better variety
   - More balanced LONG/SHORT mix
   - Consistent with market conditions

TEST SCENARIOS:
===============
1. Scan OKX Futures:
   - Should find 10-20 signals (was 3-8)
   - Should include some SHORT signals (was 0)
   - Scores should vary 55-85 (was 65-75)

2. Search BTC in downtrend:
   - Should detect SHORT signal
   - Score should be 25-40
   - Should show bearish indicators

3. Search ETH in uptrend:
   - Should detect LONG signal
   - Score should be 60-80
   - Should show bullish indicators

4. Search sideways coin:
   - May be NEUTRAL or weak signal
   - Score 45-55 range
   - Lower confidence expected
"""
