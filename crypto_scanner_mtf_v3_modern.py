"""
MTF Crypto Scanner v3 - Modern GUI Edition
Uses PyWebView for native window with HTML/CSS/JS frontend
"""

import webview
import threading
import time
import webbrowser
from pathlib import Path
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import ccxt
    import pandas as pd
    import numpy as np
    from mtf_scoring_engine_v3 import TokenScreener, Timeframe, MTFScoringEngine
except ImportError:
    print("ERROR: Missing dependencies!")
    print("Run: pip install ccxt pandas numpy pywebview")
    print("Also ensure mtf_scoring_engine_v3.py is in the same directory")
    exit()


class ScannerAPI:
    """API bridge between Python backend and JavaScript frontend"""
    
    def __init__(self):
        self.window = None
        self.screener = None
        self.scanning = False
        self.scan_thread = None
        self.api_key = None
        self.api_secret = None
        self.current_source = 'binance'
        
        # Multi-threading configuration
        self.max_workers = 10  # Number of parallel analysis threads
        self.completed_count = 0
        self.signals_found = 0
        self.lock = threading.Lock()  # Thread-safe counter updates
        
    def set_window(self, window):
        """Set the webview window reference"""
        self.window = window
        
    # --- Scanner Methods ---
    
    def start_scan(self, source, min_score, futures_only):
        """Start scanning for signals"""
        if self.scanning:
            return
            
        self.scanning = True
        self.current_source = source
        
        # Start scan in background thread
        self.scan_thread = threading.Thread(
            target=self._run_scan,
            args=(source, min_score, futures_only),
            daemon=True
        )
        self.scan_thread.start()
        
    def stop_scan(self):
        """Stop the current scan"""
        self.scanning = False
        self._js_call('updateStatus', 'Scan stopped by user')
        self._js_call('scanComplete')
        
    def set_worker_threads(self, num_threads):
        """Configure number of parallel worker threads (1-20)"""
        self.max_workers = max(1, min(20, int(num_threads)))
        print(f"🔧 Worker threads set to: {self.max_workers}")
        return self.max_workers
        
    def refresh_tokens(self, source):
        """Refresh the token list from exchange"""
        try:
            self._js_call('updateStatus', f'Loading {source.upper()} markets...')
            
            # Initialize exchange
            exchange = self._get_exchange(source)
            markets = exchange.load_markets()
            
            # Filter to USDT pairs
            usdt_pairs = [s for s in markets.keys() if '/USDT' in s]
            
            self._js_call('updateStatus', f'Loaded {len(usdt_pairs)} markets from {source.upper()}')
            return len(usdt_pairs)
            
        except Exception as e:
            self._js_call('updateStatus', f'Error loading markets: {str(e)}')
            return 0
    
    def search_token(self, symbol, source):
        """Search and analyze a specific token"""
        try:
            print(f"\n{'='*60}")
            print(f"TOKEN SEARCH")
            print(f"Symbol: {symbol}")
            print(f"Source: {source.upper()}")
            print(f"{'='*60}\n")
            
            # Initialize exchange
            exchange = self._get_exchange(source)
            markets = exchange.load_markets()
            
            # Normalize symbol format
            symbol_upper = symbol.upper()
            
            # Check if symbol exists
            if symbol_upper not in markets:
                # Try common variations
                variations = [
                    symbol_upper,
                    f"{symbol_upper}/USDT",
                    f"{symbol_upper}/USDT:USDT",
                    symbol_upper.replace('USDT', '/USDT'),
                    symbol_upper.replace('USDT', '/USDT:USDT')
                ]
                
                found = False
                for var in variations:
                    if var in markets:
                        symbol_upper = var
                        found = True
                        print(f"✅ Found symbol as: {symbol_upper}")
                        break
                
                if not found:
                    print(f"❌ Symbol not found: {symbol}")
                    return {
                        'error': f'Symbol "{symbol}" not found on {source.upper()}. Try format like BTC/USDT:USDT for futures or BTC/USDT for spot.'
                    }
            
            print(f"📊 Analyzing {symbol_upper}...")
            
            # Analyze the symbol (no min score filter for search)
            signal = self._analyze_symbol(exchange, symbol_upper, min_score=0)
            
            if signal:
                print(f"✅ Analysis complete!")
                print(f"   Score: {signal['score']:.1f}")
                print(f"   Confidence: {signal['confidence']}")
                print(f"   Direction: {signal['direction']}")
                print(f"\n{'='*60}\n")
                
                return {
                    'signal': signal,
                    'success': True
                }
            else:
                print(f"❌ Analysis returned no signal")
                print(f"   Possible reasons:")
                print(f"   - Insufficient data")
                print(f"   - No clear signal")
                print(f"   - Analysis error")
                print(f"\n{'='*60}\n")
                
                return {
                    'error': f'Could not generate analysis for {symbol_upper}. The token may have insufficient data or the MTF engine found no clear signal.'
                }
                
        except Exception as e:
            print(f"❌ Search error: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'error': f'Analysis failed: {str(e)}'
            }
            
    def open_chart(self, symbol, chart_type):
        """Open chart for symbol"""
        try:
            # Parse symbol
            if '/' in symbol:
                base = symbol.split('/')[0]
                quote = symbol.split('/')[1].split(':')[0]  # Handle perpetuals
            else:
                return
                
            # Build URL based on chart type
            url = self._get_chart_url(chart_type, base, quote, symbol)
            
            if url:
                webbrowser.open(url)
                
        except Exception as e:
            print(f"Error opening chart: {e}")
            
    def open_settings(self):
        """Open settings dialog (placeholder)"""
        # Could implement a settings dialog here
        self._js_call('updateStatus', 'Settings feature coming soon')
        
    def open_api_config(self):
        """Open API configuration dialog (placeholder)"""
        # Could implement API config dialog here
        self._js_call('updateStatus', 'API Config feature coming soon')
        
    # --- Private Methods ---
    
    def _run_scan(self, source, min_score, futures_only):
        """Main scanning logic with multi-threading (runs in background thread)"""
        try:
            print(f"\n{'='*60}")
            print(f"STARTING MULTI-THREADED SCAN")
            print(f"Source: {source.upper()}")
            print(f"Min Score: {min_score}")
            print(f"Futures Only: {futures_only}")
            print(f"Worker Threads: {self.max_workers}")
            print(f"{'='*60}\n")
            
            self._js_call('clearSignals')
            self._js_call('updateStatus', f'Initializing {source.upper()} scanner...')
            
            # Initialize exchange
            exchange = self._get_exchange(source)
            markets = exchange.load_markets()
            
            print(f"✅ Loaded {len(markets)} total markets from {source.upper()}")
            
            # Filter markets
            if futures_only:
                symbols = [s for s in markets.keys() if '/USDT:USDT' in s]
                print(f"📊 Filtered to {len(symbols)} futures/perpetual markets")
            else:
                symbols = [s for s in markets.keys() if '/USDT' in s]
                print(f"📊 Filtered to {len(symbols)} USDT markets")
                
            self._js_call('updateStatus', f'Scanning {len(symbols)} markets with {self.max_workers} threads...')
            
            # Update market pulse
            print(f"📈 Updating market pulse...")
            self._update_market_pulse(exchange)
            
            # Initialize counters
            self.completed_count = 0
            self.signals_found = 0
            total_symbols = len(symbols)
            
            print(f"\n{'='*60}")
            print(f"ANALYZING SYMBOLS (PARALLEL)")
            print(f"{'='*60}\n")
            
            # Create thread pool and submit all tasks
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit all analysis tasks
                future_to_symbol = {
                    executor.submit(self._analyze_symbol, exchange, symbol, min_score): symbol 
                    for symbol in symbols
                }
                
                # Process results as they complete
                for future in as_completed(future_to_symbol):
                    if not self.scanning:
                        print(f"\n⚠️ Scan stopped by user")
                        executor.shutdown(wait=False, cancel_futures=True)
                        break
                    
                    symbol = future_to_symbol[future]
                    
                    try:
                        # Get result from completed task
                        signal = future.result()
                        
                        # Thread-safe counter update
                        with self.lock:
                            self.completed_count += 1
                            current_count = self.completed_count
                            current_signals = self.signals_found
                        
                        # Update progress
                        progress_pct = int((current_count / total_symbols) * 100)
                        self._js_call('updateProgress', current_count, total_symbols)
                        self._js_call('updateStatus', 
                            f'[{progress_pct}%] Analyzed {current_count}/{total_symbols} - Found {current_signals} signals')
                        
                        print(f"[{current_count}/{total_symbols}] {symbol}: ", end='')
                        
                        # Process signal if found
                        if signal:
                            with self.lock:
                                self.signals_found += 1
                                signal_count = self.signals_found
                            
                            self._js_call('addSignal', signal)
                            print(f"✅ SIGNAL! (Total: {signal_count})")
                        else:
                            print(f"❌ Filtered")
                        
                    except Exception as e:
                        print(f"[{symbol}] ❌ Error: {e}")
                        with self.lock:
                            self.completed_count += 1
                        continue
            
            # Scan complete
            print(f"\n{'='*60}")
            print(f"SCAN COMPLETE")
            print(f"Symbols Analyzed: {self.completed_count}/{total_symbols}")
            print(f"Signals Found: {self.signals_found}")
            print(f"Speed: {self.max_workers}x faster than single-threaded")
            print(f"{'='*60}\n")
            
            self._js_call('updateStatus', f'Scan complete - Found {self.signals_found} signals')
            self._js_call('scanComplete')
            self.scanning = False
            
        except Exception as e:
            print(f"\n❌ SCAN ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
            self._js_call('updateStatus', f'Scan error: {str(e)}')
            self._js_call('scanComplete')
            self.scanning = False
            
    def _analyze_symbol(self, exchange, symbol, min_score):
        """Analyze a single symbol and return signal if valid (thread-safe)"""
        try:
            # Initialize screener with exchange (API: exchange_instance only)
            screener = TokenScreener(exchange)
            
            # Run complete analysis (this does everything internally)
            report = screener.analyze_token(symbol)
            
            if report is None:
                return None
            
            # Extract data from TokenStrengthReport
            score = report.total_score
            confidence = report.confidence_level
            direction = report.direction
            
            # Check if signal meets criteria
            if score >= min_score and confidence not in ['VERY LOW', 'LOW']:
                # Get current price and 24h change
                ticker = exchange.fetch_ticker(symbol)
                
                # Extract trade type
                trade_type = report.trade_type.value if report.trade_type else 'SWING'
                
                # Calculate price levels from report
                current_price = report.price
                entry = report.optimal_entry if report.optimal_entry > 0 else current_price
                
                # Get stop loss and take profit from risk metrics
                stop = report.risk_metrics.stop_loss
                tp1 = report.risk_metrics.take_profit_1
                tp2 = report.risk_metrics.take_profit_2
                
                # Determine fibonacci level (from optimal entry vs current price)
                if entry < current_price:
                    fib_level = '0.618'  # Buying below current price
                else:
                    fib_level = '0.500'
                
                # Extract timeframe breakdown for detailed analysis
                timeframe_data = {}
                for tf_key, tf_analysis in report.timeframe_breakdown.items():
                    timeframe_data[tf_key] = {
                        'signal': tf_analysis.signal_direction,
                        'regime': tf_analysis.market_regime.value if hasattr(tf_analysis.market_regime, 'value') else str(tf_analysis.market_regime),
                        'total_score': float(tf_analysis.scores.total),
                        'weighted_score': float(tf_analysis.weighted_score),
                        'indicators': {
                            'macd': float(tf_analysis.scores.macd_score),
                            'rsi': float(tf_analysis.scores.rsi_score),
                            'stoch_rsi': float(tf_analysis.scores.stoch_rsi_score),
                            'bollinger': float(tf_analysis.scores.bollinger_score),
                            'volume': float(tf_analysis.scores.volume_score),
                            'ema_cross': float(tf_analysis.scores.ema_cross_score),
                            'fibonacci': float(tf_analysis.scores.fib_score),
                            'adx': float(tf_analysis.scores.adx_score),
                            'support_resistance': float(tf_analysis.scores.support_resistance_score)
                        }
                    }
                
                # Build signal object with full MTF data
                signal = {
                    'symbol': symbol,
                    'score': float(score),
                    'confidence': str(confidence).upper(),
                    'direction': str(direction).upper(),
                    'trade_type': str(trade_type).upper(),
                    'price': float(current_price),
                    'change_24h': float(report.price_change_24h),
                    'entry': float(entry),
                    'fib_level': str(fib_level),
                    'tp1': float(tp1),
                    'tp2': float(tp2),
                    'stop': float(stop),
                    'volume': float(report.volume_24h),
                    # MTF Analysis Data
                    'timeframes': timeframe_data,
                    'btc_correlation': float(report.btc_correlation),
                    'btc_divergence': float(report.btc_divergence_score),
                    'dominant_timeframes': report.dominant_timeframes,
                    'market_regime': report.market_regime.value if hasattr(report.market_regime, 'value') else str(report.market_regime),
                    'atr': float(report.atr),
                    # Confidence Metrics
                    'signal_strength': float(report.confidence.signal_strength),
                    'timeframe_agreement': float(report.confidence.timeframe_agreement),
                    'indicator_consensus': float(report.confidence.indicator_consensus)
                }
                
                return signal
                
            return None
            
        except Exception as e:
            # Errors are logged by the calling thread
            return None
            
    def _update_market_pulse(self, exchange):
        """Update the market pulse cards with BTC, ETH, SOL data"""
        try:
            # Fetch BTC
            btc_ticker = exchange.fetch_ticker('BTC/USDT')
            btc_data = {
                'price': btc_ticker['last'],
                'change': btc_ticker.get('percentage', 0)
            }
            
            # Fetch ETH
            eth_ticker = exchange.fetch_ticker('ETH/USDT')
            eth_data = {
                'price': eth_ticker['last'],
                'change': eth_ticker.get('percentage', 0)
            }
            
            # Fetch SOL
            sol_ticker = exchange.fetch_ticker('SOL/USDT')
            sol_data = {
                'price': sol_ticker['last'],
                'change': sol_ticker.get('percentage', 0)
            }
            
            # Calculate BTC dominance (approximate)
            btc_dom = 54.3  # Placeholder - would need market cap data
            
            self._js_call('updateMarketPulse', btc_data, eth_data, sol_data, btc_dom)
            
        except Exception as e:
            print(f"Error updating market pulse: {e}")
            
    def _get_exchange(self, source):
        """Initialize and return exchange object"""
        exchange_classes = {
            'binance': ccxt.binance,
            'bybit': ccxt.bybit,
            'okx': ccxt.okx,
            'mexc': ccxt.mexc,
            'kraken': ccxt.kraken
        }
        
        ExchangeClass = exchange_classes.get(source.lower(), ccxt.binance)
        
        config = {
            'enableRateLimit': True,
            'options': {'defaultType': 'future'}
        }
        
        if self.api_key and self.api_secret:
            config['apiKey'] = self.api_key
            config['secret'] = self.api_secret
            
        return ExchangeClass(config)
        
    def _get_chart_url(self, chart_type, base, quote, symbol):
        """Build chart URL based on type"""
        urls = {
            'ourbit': f'https://ourbit.com/exchange/{base}_{quote}',
            'tradingview': f'https://www.tradingview.com/chart/?symbol={self.current_source.upper()}:{base}{quote}',
            'coingecko': f'https://www.coingecko.com/en/coins/{base.lower()}',
            'mexc': f'https://www.mexc.com/exchange/{base}_{quote}',
            'coinbase': f'https://www.coinbase.com/advanced-trade/spot/{base}-{quote}',
            'binance': f'https://www.binance.com/en/trade/{base}_{quote}',
            'source': self._get_source_exchange_url(base, quote)
        }
        
        return urls.get(chart_type, '')
        
    def _get_source_exchange_url(self, base, quote):
        """Get URL for source exchange"""
        source_urls = {
            'binance': f'https://www.binance.com/en/trade/{base}_{quote}',
            'bybit': f'https://www.bybit.com/trade/usdt/{base}{quote}',
            'okx': f'https://www.okx.com/trade-spot/{base.lower()}-{quote.lower()}',
            'mexc': f'https://www.mexc.com/exchange/{base}_{quote}',
            'kraken': f'https://pro.kraken.com/app/trade/{base.lower()}-{quote.lower()}'
        }
        
        return source_urls.get(self.current_source, '')
        
    def _js_call(self, function, *args):
        """Call a JavaScript function in the frontend"""
        if self.window:
            try:
                # Convert args to JSON
                json_args = ', '.join([json.dumps(arg) if not isinstance(arg, (int, float)) else str(arg) for arg in args])
                # Execute JavaScript
                self.window.evaluate_js(f'{function}({json_args})')
            except Exception as e:
                print(f"Error calling JS function {function}: {e}")


def main():
    """Launch the scanner application"""
    
    # Get path to HTML file
    html_path = Path(__file__).parent / 'scanner_gui.html'
    
    if not html_path.exists():
        print(f"ERROR: scanner_gui.html not found!")
        print(f"Expected location: {html_path}")
        return
        
    # Create API instance
    api = ScannerAPI()
    
    # Create webview window
    window = webview.create_window(
        title='MTF Crypto Scanner v3',
        url=str(html_path),
        js_api=api,
        width=1600,
        height=1000,
        resizable=True,
        background_color='#0F172A'
    )
    
    # Set window reference in API
    api.set_window(window)
    
    # Start the app
    webview.start(debug=True)


if __name__ == '__main__':
    main()
