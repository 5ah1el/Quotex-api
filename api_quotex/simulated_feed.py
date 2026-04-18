# -*- coding: utf-8 -*-
"""
Simulated Price Feed - Realistic forex price movements for testing
Uses random walk model with realistic volatility
"""

import asyncio
import time
import random
from typing import Dict, Optional, List


class SimulatedPriceFeed:
    """Simulated price feed using realistic forex movements"""
    
    def __init__(self):
        self.current_prices: Dict[str, float] = {}
        self.current_candles: Dict[str, dict] = {}
        self.candle_history: Dict[str, list] = {}
        self.running = False
        
        # Realistic base prices for major pairs
        self.base_prices = {
            'EURUSD_otc': 1.09234,
            'GBPUSD_otc': 1.26543,
            'USDJPY_otc': 149.876,
            'AUDUSD_otc': 0.65432,
            'USDCAD_otc': 1.35678,
            'NZDUSD_otc': 0.61234,
            'USDCHF_otc': 0.88765,
            'EURGBP_otc': 0.86321,
            'EURJPY_otc': 163.654,
            'GBPJPY_otc': 189.543,
        }
        
        # Volatility settings (daily std dev)
        self.volatility = {
            'EURUSD_otc': 0.0050,    # 0.5%
            'GBPUSD_otc': 0.0065,    # 0.65%
            'USDJPY_otc': 0.0070,    # 0.7%
            'AUDUSD_otc': 0.0060,    # 0.6%
            'USDCAD_otc': 0.0055,    # 0.55%
            'NZDUSD_otc': 0.0058,    # 0.58%
            'USDCHF_otc': 0.0052,    # 0.52%
            'EURGBP_otc': 0.0048,    # 0.48%
            'EURJPY_otc': 0.0068,    # 0.68%
            'GBPJPY_otc': 0.0075,    # 0.75%
        }
    
    async def start_streaming(self, symbols: List[str], timeframe: int = 60):
        """Start simulated price streaming"""
        self.running = True
        
        print("=" * 70)
        print("🎭 Starting SIMULATED Price Feed (Realistic Testing)")
        print("=" * 70)
        print(f"📊 Tracking {len(symbols)} symbols")
        print(f"⏱️ Timeframe: {timeframe}s")
        print(f"📈 Using realistic forex volatility models")
        print("=" * 70)
        
        # Initialize
        for symbol in symbols:
            base = self.base_prices.get(symbol, 1.0)
            self.current_prices[symbol] = base
            self.candle_history[symbol] = []
            self.current_candles[symbol] = None
        
        await self._simulation_loop(symbols, timeframe)
    
    async def _simulation_loop(self, symbols: List[str], timeframe: int):
        """Simulate realistic price movements"""
        
        last_candle_time = {}
        tick_count = 0
        
        while self.running:
            try:
                current_time = time.time()
                
                for symbol in symbols:
                    # Calculate volatility for this timeframe
                    daily_vol = self.volatility.get(symbol, 0.005)
                    tick_vol = daily_vol / (24 * 60 * 60)  # Per-second volatility
                    
                    # Add some mean reversion and momentum
                    base_price = self.base_prices.get(symbol, 1.0)
                    current = self.current_prices[symbol]
                    
                    # Mean reversion (pulls price back to base)
                    mean_reversion = (base_price - current) * 0.001
                    
                    # Momentum (trend continuation)
                    momentum = random.gauss(0, tick_vol * 10)
                    
                    # Combine effects
                    change = mean_reversion + momentum
                    new_price = current + change
                    
                    self.current_prices[symbol] = new_price
                    
                    # Update candle
                    candle_time_key = int(current_time / timeframe) * timeframe
                    
                    if symbol not in last_candle_time or last_candle_time[symbol] != candle_time_key:
                        # New candle period
                        if self.current_candles[symbol]:
                            # Save completed candle
                            completed = self.current_candles[symbol].copy()
                            self.candle_history[symbol].append(completed)
                            
                            # Keep last 100 candles
                            if len(self.candle_history[symbol]) > 100:
                                self.candle_history[symbol] = self.candle_history[symbol][-100:]
                            
                            if tick_count % 10 == 0:  # Print every 10 candles
                                print(f"💾 {symbol} candle closed: {completed['close']:.5f} "
                                      f"(H:{completed['high']:.5f} L:{completed['low']:.5f})")
                        
                        # Create new candle
                        self.current_candles[symbol] = {
                            'timestamp': current_time,
                            'open': new_price,
                            'high': new_price,
                            'low': new_price,
                            'close': new_price,
                            'volume': random.randint(100, 1000),
                            'ticks': 1
                        }
                        last_candle_time[symbol] = candle_time_key
                    else:
                        # Update existing candle
                        candle = self.current_candles[symbol]
                        candle['high'] = max(candle['high'], new_price)
                        candle['low'] = min(candle['low'], new_price)
                        candle['close'] = new_price
                        candle['ticks'] += 1
                
                tick_count += 1
                
                # Update every 0.5 seconds for smooth updates
                await asyncio.sleep(0.5)
                
            except Exception as e:
                print(f"❌ Simulation error: {e}")
                await asyncio.sleep(2)
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for symbol"""
        return self.current_prices.get(symbol)
    
    def get_current_candle(self, symbol: str) -> Optional[dict]:
        """Get current forming candle"""
        return self.current_candles.get(symbol)
    
    def get_candle_history(self, symbol: str, count: int = 50) -> list:
        """Get historical candles"""
        history = self.candle_history.get(symbol, [])
        return history[-count:]
    
    def stop(self):
        """Stop streaming"""
        self.running = False
        print("⏹️ Simulated price feed stopped")
