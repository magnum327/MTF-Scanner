#!/usr/bin/env python3
"""
MTF Scoring Engine v3 - Auto-Patcher
Fixes 4 critical issues:
1. SHORT signal detection (broken inversion logic)
2. Thresholds too high (missing good signals)
3. Quality multipliers too harsh (killing signals)
4. Missing SHORT quality checks

Usage:
    python patch_mtf_engine.py path/to/mtf_scoring_engine_v3.py
"""

import sys
import re
from pathlib import Path

def patch_engine(file_path: str):
    """Apply all fixes to the MTF engine"""
    
    print("🔧 MTF Engine Auto-Patcher")
    print("="*60)
    
    # Read file
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    changes = []
    
    # ========================================================================
    # FIX #1: Threshold Constants
    # ========================================================================
    print("\n📊 Fix #1: Adjusting thresholds...")
    
    # LONG_THRESHOLD
    pattern1 = r'LONG_THRESHOLD\s*=\s*62\.0'
    if re.search(pattern1, content):
        content = re.sub(pattern1, 'LONG_THRESHOLD = 55.0', content)
        changes.append("✅ LONG_THRESHOLD: 62.0 → 55.0")
    
    # SHORT_THRESHOLD
    pattern2 = r'SHORT_THRESHOLD\s*=\s*62\.0'
    if re.search(pattern2, content):
        content = re.sub(pattern2, 'SHORT_THRESHOLD = 45.0', content)
        changes.append("✅ SHORT_THRESHOLD: 62.0 → 45.0")
    
    # STRONG_CONFIDENCE
    pattern3 = r'STRONG_CONFIDENCE\s*=\s*68\.0'
    if re.search(pattern3, content):
        content = re.sub(pattern3, 'STRONG_CONFIDENCE = 65.0', content)
        changes.append("✅ STRONG_CONFIDENCE: 68.0 → 65.0")
    
    # ELITE_CONFIDENCE
    pattern4 = r'ELITE_CONFIDENCE\s*=\s*76\.0'
    if re.search(pattern4, content):
        content = re.sub(pattern4, 'ELITE_CONFIDENCE = 72.0', content)
        changes.append("✅ ELITE_CONFIDENCE: 76.0 → 72.0")
    
    # ========================================================================
    # FIX #2: SHORT Detection Logic (CRITICAL!)
    # ========================================================================
    print("\n🎯 Fix #2: Fixing SHORT signal detection...")
    
    # Find and fix the broken SHORT detection
    pattern5 = r'elif\s+scores\.total\s*<=\s*\(100\s*-\s*cls\.SHORT_THRESHOLD\):'
    if re.search(pattern5, content):
        content = re.sub(
            pattern5,
            'elif scores.total <= cls.SHORT_THRESHOLD:',
            content
        )
        changes.append("✅ SHORT detection: Fixed inversion bug")
    else:
        # Check if already fixed
        if 'elif scores.total <= cls.SHORT_THRESHOLD:' in content:
            changes.append("✓ SHORT detection: Already fixed")
        else:
            changes.append("⚠️ SHORT detection: Pattern not found - manual check needed")
    
    # ========================================================================
    # FIX #3: Quality Multipliers (Make Less Harsh)
    # ========================================================================
    print("\n💎 Fix #3: Adjusting quality multipliers...")
    
    # LONG quality checks
    fixes_3 = [
        (r'if scores_4h\.rsi_score < 40 and scores_4h\.macd_score < 50:\s*quality_multiplier \*= 0\.85',
         'if scores_4h.rsi_score < 35 and scores_4h.macd_score < 40:\n                    quality_multiplier *= 0.92',
         'LONG RSI/MACD check'),
        
        (r'if scores_4h\.rsi_score < 30:\s*quality_multiplier \*= 0\.90',
         'if scores_4h.rsi_score < 25:\n                    quality_multiplier *= 0.95',
         'LONG RSI threshold'),
        
        (r'if scores_1h\.rsi_score < 25:\s*quality_multiplier \*= 0\.92',
         'if scores_1h.rsi_score < 20:\n                            quality_multiplier *= 0.96',
         'LONG 1H RSI check'),
    ]
    
    for pattern, replacement, desc in fixes_3:
        if re.search(pattern, content):
            content = re.sub(pattern, replacement, content)
            changes.append(f"✅ {desc}: Made less harsh")
    
    # SHORT quality checks
    fixes_4 = [
        (r'if scores_4h\.rsi_score > 60 and scores_4h\.macd_score > 50:\s*quality_multiplier \*= 0\.85',
         'if scores_4h.rsi_score > 65 and scores_4h.macd_score > 60:\n                    quality_multiplier *= 0.92',
         'SHORT RSI/MACD check'),
        
        (r'if scores_4h\.rsi_score > 70:\s*quality_multiplier \*= 0\.90',
         'if scores_4h.rsi_score > 75:\n                    quality_multiplier *= 0.95',
         'SHORT RSI threshold'),
        
        (r'if scores_1h\.rsi_score > 75:\s*quality_multiplier \*= 0\.92',
         'if scores_1h.rsi_score > 80:\n                            quality_multiplier *= 0.96',
         'SHORT 1H RSI check'),
    ]
    
    for pattern, replacement, desc in fixes_4:
        if re.search(pattern, content):
            content = re.sub(pattern, replacement, content)
            changes.append(f"✅ {desc}: Made less harsh")
    
    # ========================================================================
    # FIX #4: Additional Quality Checks
    # ========================================================================
    print("\n🔍 Fix #4: Adjusting additional quality checks...")
    
    # LONG additional check
    pattern6 = r'if s\.macd_score < 25 and s\.rsi_score < 25:\s*quality_multiplier \*= 0\.92'
    if re.search(pattern6, content):
        content = re.sub(
            pattern6,
            'if s.macd_score < 20 and s.rsi_score < 20:\n                        quality_multiplier *= 0.94',
            content
        )
        changes.append("✅ LONG additional check: Made less harsh")
    
    # Add missing SHORT check (this is trickier, need to find the right location)
    if "elif overall_direction == \"SHORT\":" in content:
        # Check if SHORT quality check already exists
        if not re.search(r'if s\.macd_score > 80 and s\.rsi_score > 80:', content):
            # Find the LONG check and add SHORT check after it
            long_check_pattern = r'(if overall_direction == "LONG":.*?quality_multiplier \*= 0\.94)'
            if re.search(long_check_pattern, content, re.DOTALL):
                # Add SHORT check after LONG
                short_check = """
            
            elif overall_direction == "SHORT":
                if '4h' in timeframe_analyses:
                    s = timeframe_analyses['4h'].scores
                    if s.macd_score > 80 and s.rsi_score > 80:
                        quality_multiplier *= 0.94"""
                
                # Find the end of LONG block
                insertion_point = content.find("if overall_direction == \"LONG\":")
                if insertion_point != -1:
                    # Find next line after this block
                    end_of_block = content.find("\n            \n", insertion_point)
                    if end_of_block != -1:
                        content = content[:end_of_block] + short_check + content[end_of_block:]
                        changes.append("✅ SHORT additional check: Added (was missing)")
    
    # ========================================================================
    # FIX #5: Confidence Level Names
    # ========================================================================
    print("\n📈 Fix #5: Updating confidence level names...")
    
    # Replace "ELITE" with "VERY HIGH"
    if 'confidence_level = "ELITE"' in content:
        content = content.replace('confidence_level = "ELITE"', 'confidence_level = "VERY HIGH"')
        changes.append("✅ Confidence: ELITE → VERY HIGH")
    
    # Replace "WEAK" with "LOW"  
    if 'confidence_level = "WEAK"' in content:
        content = content.replace('confidence_level = "WEAK"', 'confidence_level = "LOW"')
        changes.append("✅ Confidence: WEAK → LOW")
    
    # Update confidence threshold from 60 to 55
    pattern7 = r'elif final_score >= 60:\s*confidence_level = "MODERATE"'
    if re.search(pattern7, content):
        content = re.sub(
            pattern7,
            'elif final_score >= 55:\n            confidence_level = "MODERATE"',
            content
        )
        changes.append("✅ Confidence threshold: 60 → 55")
    
    # ========================================================================
    # Save Results
    # ========================================================================
    print("\n" + "="*60)
    
    if content == original_content:
        print("⚠️  No changes made - file may already be patched or patterns not found")
        return False
    
    # Create backup
    backup_path = file_path + '.backup'
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(original_content)
    print(f"💾 Backup saved: {backup_path}")
    
    # Write patched version
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✅ Patched file saved: {file_path}")
    
    # Print summary
    print(f"\n📊 Applied {len(changes)} fixes:")
    for change in changes:
        print(f"   {change}")
    
    print("\n" + "="*60)
    print("✨ Patching complete!")
    print("\n🚀 Next steps:")
    print("   1. Restart your scanner")
    print("   2. Run a test scan")
    print("   3. Verify SHORT signals appear")
    print("   4. Check score distribution (should be 55-85)")
    
    return True

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python patch_mtf_engine.py <path_to_mtf_scoring_engine_v3.py>")
        print("\nExample:")
        print("  python patch_mtf_engine.py ./mtf_scoring_engine_v3.py")
        sys.exit(1)
    
    engine_path = sys.argv[1]
    
    if not Path(engine_path).exists():
        print(f"❌ Error: File not found: {engine_path}")
        sys.exit(1)
    
    try:
        success = patch_engine(engine_path)
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"❌ Error during patching: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
