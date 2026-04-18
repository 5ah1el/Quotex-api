# -*- coding: utf-8 -*-
"""
Live Stream Module - Real-time candle streaming from Quotex
Manages WebSocket connection and streams live market data
"""

import asyncio
import time
from datetime import datetime
from collections import deque
from typing import Dict, List, Optional, Callable

from .client import AsyncQuotexClient
from .login import load_config, get_ssid


class QuotexLiveStream:
    """Real-time stream from Quotex WebSocket API"""
    
    def __init__(self):
        self.client = None
        self.running = False
        
        # Configuration
        self.symbols: List[str] = []
        self.timeframes: List[int] = [60, 300]  # 1-min, 5-min
        self.signal_before_seconds = 3
        
        # Data storage
        self.candles: Dict[str, deque] = {}  # symbol -> deque of closed candles
        self.current_candles: Dict[str, dict] = {}  # symbol -> forming candle
        self.callbacks: List[Callable] = []
        
        # Timing
        self.candle_start_times: Dict[str, float] = {}
        self.last_signal_times: Dict[str, float] = {}
        self.signal_cooldown = 15  # Seconds between signals per symbol
        
        # Server time sync
        self.server_time_offset = 0.0
        self.last_sync_time = 0
        
        # State
        self.connected = False
        self.market_ready = False
        self.min_candles_needed = 5
        
    def add_callback(self, callback: Callable):
        """Register callback for new candle data"""
        self.callbacks.append(callback)
    
    async def connect(self, is_demo: bool = True) -> bool:
        """Connect to Quotex (demo or live)"""
        try:
            print("🔌 Connecting to Quotex...")
            
            # Load credentials
            creds = load_config()
            if not creds.get('email') or not creds.get('password'):
                print("❌ No credentials found in sessions/config.json")
                return False
            
            # Get session token
            print("🔑 Obtaining session token...")
            success, session_data = await get_ssid(
                email=creds.get('email'),
                password=creds.get('password'),
                is_demo=is_demo
            )
            
            if not success:
                print("❌ Failed to obtain SSID")
                return False
            
            ssid = session_data.get('ssid') or session_data.get('token')
            if not ssid:
                print("❌ No SSID/token received")
                return False
            
            print("✅ Session token obtained")
            
            # Initialize client
            self.client = AsyncQuotexClient(
                ssid=ssid,
                is_demo=is_demo,
                persistent_connection=True,
                auto_reconnect=True
            )
            
            # Connect
            print("🌐 Establishing WebSocket connection...")
            connected = await self.client.connect()
            
            if not connected:
                print("❌ Connection failed")
                return False
            
            print("✅ Connected to Quotex successfully!")
            
            # Get balance
            balance = await self.client.get_balance()
            bal_value = getattr(balance, 'balance', 0.0)
            print(f"💰 Account Balance: ${bal_value:.2f} ({'DEMO' if is_demo else 'LIVE'})")
            print(f"👤 User ID: {getattr(self.client, 'uid', 'Unknown')}")
            
            self.connected = True
            await self._sync_server_time()
            
            return True
            
        except Exception as e:
            print(f"❌ Connection error: {e}")
            import traceback
            print(traceback.format_exc())
            return False
    
    async def _sync_server_time(self):
        """Synchronize with Quotex server time"""
        try:
            if self.client and hasattr(self.client, 'server_time') and self.client.server_time:
                server_ts = self.client.server_time.server_timestamp
                local_ts = self.client.server_time.local_timestamp
                self.server_time_offset = server_ts - local_ts
                self.last_sync_time = time.time()
                print(f"⏰ Server time synced: offset = {self.server_time_offset:.2f}s")
        except Exception as e:
            print(f"⚠️ Time sync failed: {e}")
            self.server_time_offset = 0.0
    
    async def start(self, symbols: List[str], timeframes: List[int]):
        """Start streaming live data"""
        self.symbols = symbols
        self.timeframes = timeframes
        
        if not self.connected:
            if not await self.connect():
                return
        
        self.running = True
        print("=" * 70)
        print("🚀 Starting Live Stream")
        print("=" * 70)
        print(f"📊 Tracking {len(symbols)} symbols")
        print(f"⏱️ Timeframes: {timeframes}")
        print(f"⚡ Signals: {self.signal_before_seconds}s before candle close")
        print("=" * 70)
        
        # Subscribe to real-time ticks for all symbols
        for symbol in symbols:
            if hasattr(self.client, 'subscribe_asset'):
                await self.client.subscribe_asset(symbol)
                print(f"📡 Subscribed to live ticks for {symbol}")
            else:
                print(f"⚠️ Client missing subscribe_asset, following via history polling")
                # Fallback to older behavior if method is missing
                await self.client.get_candles_dataframe(symbol, timeframes[0], count=1)
        
        # Initialize storage
        for symbol in symbols:
            if symbol not in self.candles:
                self.candles[symbol] = deque(maxlen=500)
            
            # Initialize current candles if needed
            for tf in timeframes:
                key = f"{symbol}_{tf}"
                if key not in self.current_candles:
                    self.current_candles[key] = None
            
            # Fetch initial historical candles if not enough
            print(f"📚 Checking historical data for {symbol}...")
            for tf in timeframes:
                if len(self.get_candle_history(symbol, tf)) < 5:
                    await self._fetch_initial_candles(symbol, tf)
        
        # Start streaming
        await self._stream_loop()
    
    async def _stream_loop(self):
        """Main streaming loop"""
        print("📡 Starting candle stream...")
        
        while self.running:
            try:
                current_time = time.time() + self.server_time_offset
                
                for symbol in self.symbols:
                    for tf in self.timeframes:
                        key = f"{symbol}_{tf}"
                        
                        # Initialize timing - calculate current candle start time
                        if key not in self.candle_start_times:
                            # Calculate when current candle started (aligned to timeframe)
                            current_time = time.time() + self.server_time_offset
                            candle_start = int(current_time / tf) * tf
                            self.candle_start_times[key] = candle_start
                        
                        elapsed = current_time - self.candle_start_times[key]
                        
                        # Debug: print timing every 10 seconds
                        if int(elapsed) % 10 == 0 and int(elapsed) != int(elapsed - 0.5):
                            print(f"  ⏱️ {symbol} [{tf}s]: Elapsed={elapsed:.1f}s, Remaining={tf - elapsed:.1f}s")
                        
                        if elapsed >= tf:
                            # Candle closed
                            await self._handle_candle_close(symbol, tf, key)
                            self.candle_start_times[key] = current_time
                        else:
                            # Update forming candle (more frequently to catch all ticks)
                            if int(elapsed) % 2 == 0:
                                await self._update_forming_candle(symbol, tf, key)
                            
                            # Check for signal timing
                            time_remaining = tf - elapsed
                            if 1.0 <= time_remaining <= 4.0:
                                await self._check_signal_timing(symbol, tf, key)
                
                # Check market readiness
                if not self.market_ready:
                    await self._check_market_readiness()
                
                # Sync time periodically
                if time.time() - self.last_sync_time > 60:
                    await self._sync_server_time()
                
                await asyncio.sleep(0.5)
                
            except Exception as e:
                print(f"❌ Stream error: {e}")
                await asyncio.sleep(2)
    
    async def _handle_candle_close(self, symbol: str, tf: int, key: str):
        """Handle closed candle"""
        # Save forming candle to history
        current = self.current_candles.get(key)
        if current:
            closed_candle = current.copy()
            self.candles[symbol].append(closed_candle)
            print(f"💾 {symbol} [{tf}s] candle closed - "
                  f"Total candles: {len(self.candles[symbol])}, "
                  f"Close: {closed_candle['close']:.5f}")
        else:
            print(f"⚠️ {symbol} [{tf}s] candle closed but NO current candle data!")
        
        # Reset current candle for next period
        self.current_candles[key] = None
    
    async def _fetch_initial_candles(self, symbol: str, tf: int):
        """Fetch initial historical candles ONCE at start"""
        try:
            if not self.client or not self.client.is_connected:
                return
            
            count = 50  # Get 50 historical candles to start
            candles_df = await self.client.get_candles_dataframe(symbol, tf, count=count)
            
            if candles_df is None or candles_df.empty:
                return
            
            # Parse and store candles
            if symbol not in self.candles:
                self.candles[symbol] = deque(maxlen=500)
                
            for idx, row in candles_df.iterrows():
                candle = {
                    'timestamp': idx.timestamp() if hasattr(idx, 'timestamp') else time.time(),
                    'open': float(row['open']),
                    'high': float(row['high']),
                    'low': float(row['low']),
                    'close': float(row['close']),
                    'volume': float(row.get('volume', 0))
                }
                
                # Only add if not duplicate
                if not self.candles[symbol] or candle['timestamp'] > self.candles[symbol][-1]['timestamp']:
                    self.candles[symbol].append(candle)
            
            print(f"📚 Fetched {len(candles_df)} initial candles for {symbol}")
                    
        except Exception as e:
            print(f"⚠️ Error fetching initial candles for {symbol}: {e}")
    
    async def _update_forming_candle(self, symbol: str, tf: int, key: str):
        """Update current forming candle using live WebSocket ticks"""
        try:
            if not self.client:
                return
            
            # Get latest price from client's fast store or last price
            current_price = self.client.get_last_price(symbol)
            
            if current_price is None:
                # Fallback to dataframe if no tick received yet
                candles_df = await self.client.get_candles_dataframe(symbol, tf, count=1)
                if candles_df is not None and not candles_df.empty:
                    idx, row = list(candles_df.iterrows())[-1]
                    current_price = float(row['close'])
                else:
                    return

            # Get existing or create new forming candle
            candle_data = self.current_candles.get(key)
            now = time.time()
            
            if not candle_data:
                candle_data = {
                    'timestamp': int(now / tf) * tf,
                    'open': current_price,
                    'high': current_price,
                    'low': current_price,
                    'close': current_price,
                    'volume': 0,
                    'ticks': 1
                }
            else:
                candle_data['high'] = max(candle_data['high'], current_price)
                candle_data['low'] = min(candle_data['low'], current_price)
                candle_data['close'] = current_price
                candle_data['ticks'] += 1
            
            self.current_candles[key] = candle_data
            
        except Exception as e:
            print(f"⚠️ Error updating candle for {symbol}: {e}")
    
    async def _check_signal_timing(self, symbol: str, tf: int, key: str):
        """Check if it's time to generate a signal"""
        current_time = time.time()
        
        # Check cooldown
        if key in self.last_signal_times:
            if current_time - self.last_signal_times[key] < self.signal_cooldown:
                return
        
        # Check if we have enough data
        history = self.get_candle_history(symbol, tf, count=self.min_candles_needed)
        if len(history) < 5:
            return
        
        # Add current forming candle
        current_candle = self.current_candles.get(key)
        if current_candle:
            history.append(current_candle)
        
        # Trigger signal
        self.last_signal_times[key] = current_time
        
        print(f"🔔 Signal time: {symbol} [{tf}s] - {len(history)} candles, Current: {current_candle is not None}")
        
        # Call callbacks
        for callback in self.callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(symbol, tf, history, current_candle)
                else:
                    callback(symbol, tf, history, current_candle)
            except Exception as e:
                print(f"❌ Callback error: {e}")
                import traceback
                print(traceback.format_exc())
    
    async def _check_market_readiness(self):
        """Check if enough data collected for analysis"""
        total_candles = sum(len(candles) for candles in self.candles.values())
        
        if total_candles >= len(self.symbols) * self.min_candles_needed:
            self.market_ready = True
            print("=" * 70)
            print("✅ Market Analysis Complete!")
            print(f"📊 Total candles: {total_candles}")
            print("🚀 Ready to generate signals!")
            print("=" * 70)
    
    def get_candle_history(self, symbol: str, tf: int, count: int = 50) -> List[dict]:
        """Get historical candles"""
        if symbol not in self.candles:
            return []
        return list(self.candles[symbol])[-count:]
    
    def get_current_candle(self, symbol: str, tf: int) -> Optional[dict]:
        """Get current forming candle"""
        key = f"{symbol}_{tf}"
        return self.current_candles.get(key)
    
    async def stop(self):
        """Stop streaming"""
        self.running = False
        print("🛑 Stopping live stream...")
        
        if self.client:
            try:
                await self.client.disconnect()
                print("✅ Disconnected from Quotex")
            except Exception as e:
                print(f"❌ Disconnect error: {e}")
