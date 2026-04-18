# -*- coding: utf-8 -*-
"""
Trading Signal Dashboard - Real-time monitoring with advanced signal generation
Uses customtkinter for modern GUI
"""

import asyncio
import threading
import time
import os
import sys
from datetime import datetime
from collections import deque

# Add project root to path so we can import api_quotex
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    import customtkinter as ctk
    from tkinter import messagebox
    HAS_GUI = True
except ImportError:
    print("⚠️ customtkinter not installed. Run: pip install customtkinter")
    HAS_GUI = False

from api_quotex.live_stream import QuotexLiveStream
from api_quotex.signal_engine import SignalEngine
from api_quotex.simulated_feed import SimulatedPriceFeed


class TradingDashboard:
    """Modern trading dashboard with real-time signals"""
    
    def __init__(self):
        if not HAS_GUI:
            raise ImportError("customtkinter is required")
        
        # Setup main window
        self.root = ctk.CTk()
        self.root.title("Quotex Trading Signal Dashboard - 2026")
        self.root.geometry("1400x900")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Bot state
        self.running = False
        self.paused = False
        self.stream_thread = None
        self.event_loop = None
        
        # Trading components
        self.stream = QuotexLiveStream()
        self.signal_engine = SignalEngine()
        self.simulated_feed = SimulatedPriceFeed()
        
        # Configuration
        self.selected_symbols = []
        self.selected_timeframe = 60  # 1-min default
        self.is_demo = True
        
        # Signals history
        self.signals_history = []
        self.max_signals_display = 100
        
        # Build UI
        self.setup_ui()
    
    def setup_ui(self):
        """Setup complete UI layout"""
        # Main container
        self.main_frame = ctk.CTkFrame(self.root)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Left panel - Controls
        self.left_panel = ctk.CTkFrame(self.main_frame, width=350)
        self.left_panel.pack(side="left", fill="y", padx=(0, 10))
        self.left_panel.pack_propagate(False)
        
        # Right panel - Dashboard
        self.right_panel = ctk.CTkFrame(self.main_frame)
        self.right_panel.pack(side="right", fill="both", expand=True)
        
        self.setup_left_panel()
        self.setup_right_panel()
    
    def setup_left_panel(self):
        """Setup control panel"""
        # Title
        ctk.CTkLabel(
            self.left_panel,
            text="🚀 Quotex Signal Dashboard",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(pady=(20, 10))
        
        # Status
        self.status_label = ctk.CTkLabel(
            self.left_panel,
            text="⚫ Status: Stopped",
            font=ctk.CTkFont(size=14)
        )
        self.status_label.pack(pady=5)
        
        # Control buttons
        btn_frame = ctk.CTkFrame(self.left_panel)
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        self.btn_start = ctk.CTkButton(
            btn_frame,
            text="▶ Start",
            command=self.start_dashboard,
            fg_color="green",
            hover_color="darkgreen",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.btn_start.pack(fill="x", padx=10, pady=5)
        
        self.btn_pause = ctk.CTkButton(
            btn_frame,
            text="⏸ Pause",
            command=self.toggle_pause,
            state="disabled",
            fg_color="orange",
            hover_color="darkorange",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.btn_pause.pack(fill="x", padx=10, pady=5)
        
        self.btn_stop = ctk.CTkButton(
            btn_frame,
            text="⏹ Stop",
            command=self.stop_dashboard,
            state="disabled",
            fg_color="red",
            hover_color="darkred",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.btn_stop.pack(fill="x", padx=10, pady=5)
        
        # Timeframe selection
        tf_frame = ctk.CTkFrame(self.left_panel)
        tf_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            tf_frame,
            text="⏱️ Timeframe:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(pady=(10, 5))
        
        self.tf_var = ctk.StringVar(value="60")
        ctk.CTkOptionMenu(
            tf_frame,
            values=["60 (1 min)", "300 (5 min)"],
            variable=self.tf_var,
            command=self.update_timeframe,
            font=ctk.CTkFont(size=12)
        ).pack(pady=5, padx=10)
        
        ctk.CTkLabel(
            tf_frame,
            text="🎯 Signal 3s before candle close",
            font=ctk.CTkFont(size=10),
            text_color="green"
        ).pack(pady=(0, 10))
        
        # Market selection
        market_frame = ctk.CTkFrame(self.left_panel)
        market_frame.pack(fill="both", padx=10, pady=10, expand=True)
        
        ctk.CTkLabel(
            market_frame,
            text="💱 Select Markets:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(pady=(10, 5))
        
        # Popular OTC markets
        self.market_scroll = ctk.CTkScrollableFrame(market_frame, height=400)
        self.market_scroll.pack(fill="both", padx=5, pady=5, expand=True)
        
        # Predefined markets
        self.markets = [
            "EURUSD_otc", "GBPUSD_otc", "USDJPY_otc",
            "AUDUSD_otc", "USDCAD_otc", "EURGBP_otc",
            "EURJPY_otc", "GBPJPY_otc", "AUDCAD_otc",
            "BTCUSD_otc", "ETHUSD_otc"
        ]
        
        self.market_vars = {}
        for market in self.markets:
            var = ctk.BooleanVar(value=False)
            cb = ctk.CTkCheckBox(
                self.market_scroll,
                text=market,
                variable=var,
                font=ctk.CTkFont(size=11)
            )
            cb.pack(anchor="w", padx=10, pady=2)
            self.market_vars[market] = var
        
        # Select buttons
        select_frame = ctk.CTkFrame(market_frame)
        select_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(
            select_frame,
            text="Select All",
            command=self.select_all,
            width=100,
            font=ctk.CTkFont(size=11)
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            select_frame,
            text="Deselect All",
            command=self.deselect_all,
            width=100,
            font=ctk.CTkFont(size=11)
        ).pack(side="right", padx=5)
    
    def setup_right_panel(self):
        """Setup dashboard panel"""
        # Title
        ctk.CTkLabel(
            self.right_panel,
            text="📊 Live Trading Signals",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(10, 5))
        
        # Stats frame
        stats_frame = ctk.CTkFrame(self.right_panel)
        stats_frame.pack(fill="x", padx=10, pady=5)
        
        self.total_label = ctk.CTkLabel(stats_frame, text="Total: 0", font=ctk.CTkFont(size=14))
        self.total_label.pack(side="left", padx=20, pady=10)
        
        self.call_label = ctk.CTkLabel(stats_frame, text="CALL: 0", font=ctk.CTkFont(size=14), text_color="green")
        self.call_label.pack(side="left", padx=20, pady=10)
        
        self.put_label = ctk.CTkLabel(stats_frame, text="PUT: 0", font=ctk.CTkFont(size=14), text_color="red")
        self.put_label.pack(side="left", padx=20, pady=10)
        
        self.accuracy_label = ctk.CTkLabel(stats_frame, text="Accuracy: N/A", font=ctk.CTkFont(size=14), text_color="yellow")
        self.accuracy_label.pack(side="left", padx=20, pady=10)
        
        # Signals table header
        header_frame = ctk.CTkFrame(self.right_panel)
        header_frame.pack(fill="x", padx=10, pady=(10, 0))
        
        headers = ["Time", "Symbol", "TF", "Signal", "Quality", "Confidence", "Price", "Reasons"]
        widths = [80, 120, 60, 70, 70, 80, 90, 400]
        
        for header, width in zip(headers, widths):
            ctk.CTkLabel(
                header_frame,
                text=header,
                font=ctk.CTkFont(size=12, weight="bold"),
                width=width
            ).pack(side="left", padx=2)
        
        # Signals list
        self.signals_scroll = ctk.CTkScrollableFrame(self.right_panel, height=550)
        self.signals_scroll.pack(fill="both", padx=10, pady=5, expand=True)
        
        # Log frame
        log_frame = ctk.CTkFrame(self.right_panel)
        log_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(
            log_frame,
            text="📝 Activity Log:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=10, pady=5)
        
        self.log_text = ctk.CTkTextbox(log_frame, height=100, font=ctk.CTkFont(size=11))
        self.log_text.pack(fill="x", padx=10, pady=5)
    
    def select_all(self):
        """Select all markets"""
        for var in self.market_vars.values():
            var.set(True)
    
    def deselect_all(self):
        """Deselect all markets"""
        for var in self.market_vars.values():
            var.set(False)
    
    def update_timeframe(self, value):
        """Update selected timeframe"""
        self.selected_timeframe = int(value.split()[0])
        self.log_message(f"⏱️ Timeframe changed to {self.selected_timeframe}s")
    
    def get_selected_markets(self):
        """Get selected markets"""
        return [m for m, var in self.market_vars.items() if var.get()]
    
    def start_dashboard(self):
        """Start the dashboard"""
        self.selected_symbols = self.get_selected_markets()
        
        if not self.selected_symbols:
            messagebox.showwarning("No Markets", "Please select at least one market!")
            return
        
        self.running = True
        self.paused = False
        
        # Update UI
        self.status_label.configure(text="🟢 Status: Running", text_color="green")
        self.btn_start.configure(state="disabled")
        self.btn_pause.configure(state="normal")
        self.btn_stop.configure(state="normal")
        
        self.log_message(f"🚀 Starting with {len(self.selected_symbols)} markets")
        self.log_message(f"📊 Symbols: {', '.join(self.selected_symbols[:5])}")
        self.log_message(f"⏱️ Timeframe: {self.selected_timeframe}s")
        
        # Start in separate thread
        self.stream_thread = threading.Thread(target=self.run_stream, daemon=True)
        self.stream_thread.start()
    
    def toggle_pause(self):
        """Toggle pause/resume"""
        self.paused = not self.paused
        
        if self.paused:
            self.btn_pause.configure(text="▶ Resume")
            self.status_label.configure(text="🟡 Status: Paused", text_color="yellow")
            self.log_message("⏸️ Dashboard paused")
        else:
            self.btn_pause.configure(text="⏸ Pause")
            self.status_label.configure(text="🟢 Status: Running", text_color="green")
            self.log_message("▶️ Dashboard resumed")
    
    def stop_dashboard(self):
        """Stop the dashboard"""
        self.running = False
        self.paused = False
        
        # Stop simulated feed
        if hasattr(self, 'simulated_feed'):
            self.simulated_feed.stop()
        
        self.status_label.configure(text="⚫ Status: Stopped", text_color="white")
        self.btn_start.configure(state="normal")
        self.btn_pause.configure(state="disabled", text="⏸ Pause")
        self.btn_stop.configure(state="disabled")
        
        self.log_message("⏹️ Dashboard stopped")
    
    def run_stream(self):
        """Run stream in separate thread"""
        try:
            self.event_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.event_loop)
            self.event_loop.run_until_complete(self.main_loop())
        except Exception as e:
            self.log_message(f"❌ Error: {e}")
            import traceback
            self.log_message(traceback.format_exc())
        finally:
            if self.event_loop and self.event_loop.is_running():
                self.event_loop.close()
            self.root.after(0, self.on_stopped)
    
    async def main_loop(self):
        """Main async loop"""
        try:
            # Connect to Quotex for historical data
            self.log_message("🔌 Connecting to Quotex for historical data...")
            if not await self.stream.connect(is_demo=self.is_demo):
                self.log_message("❌ Failed to connect to Quotex")
                return
            
            self.log_message("✅ Connected to Quotex")
            
            # Fetch initial historical candles from Quotex
            self.log_message("📚 Fetching historical candles from Quotex...")
            for symbol in self.selected_symbols:
                try:
                    # Increase wait time for real history
                    await asyncio.sleep(1) 
                    await self.stream._fetch_initial_candles(symbol, self.selected_timeframe)
                    candle_count = len(self.stream.candles.get(symbol, []))
                    self.log_message(f"📊 {symbol}: {candle_count} historical candles loaded")
                except Exception as e:
                    self.log_message(f"⚠️ Failed to fetch {symbol}: {e}")
            
            # Prioritize real data if we have ANY real candles
            total_real_candles = sum(len(self.stream.candles.get(s, [])) for s in self.selected_symbols)
            
            if total_real_candles < 10:
                self.log_message(f"⚠️ Only {total_real_candles} real candles, filling gap with simulated history...")
                # Generate simulated historical candles ONLY for the gap
                for symbol in self.selected_symbols:
                    if len(self.stream.candles.get(symbol, [])) < 20:
                        await self._generate_simulated_history(symbol)
            
            # Configure stream
            self.stream.signal_before_seconds = 3
            self.stream.signal_cooldown = 15
            self.stream.min_candles_needed = 15
            
            # Register callback
            self.stream.add_callback(self.on_new_data)
            
            # Start streaming live data
            self.log_message("📡 Starting live market data stream...")
            await self.stream.start(self.selected_symbols, [self.selected_timeframe])
            
        except Exception as e:
            self.log_message(f"❌ Stream error: {e}")
            import traceback
            self.log_message(traceback.format_exc())
    
    async def on_new_data(self, symbol: str, tf: int, history: list, current: dict):
        """Handle new candle data"""
        if self.paused:
            return
        
        # Generate signal
        if len(history) >= 20 and current:
            signal = self.signal_engine.generate_signal(
                history[:-1],  # Closed candles
                current,
                symbol,
                tf
            )
            
            if signal:
                self.log_message(
                    f"📊 {symbol} | {signal['direction']} | "
                    f"Conf: {signal['confidence']:.0%} | "
                    f"Quality: {signal['quality']}"
                )
                
                # Update UI
                self.root.after(0, self.add_signal, signal)
            else:
                # Debug: show why no signal
                self.log_message(f"⏳ {symbol} | No clear signal (market neutral)")
    
    async def run_simulated_feed(self):
        """Run simulated price feed"""
        await self.simulated_feed.start_streaming(
            self.selected_symbols,
            self.selected_timeframe
        )
    
    async def run_signal_checker(self):
        """Monitor markets and generate signals with 3s lead time"""
        self.log_message("🚀 Signal Checker Started (3s Safety Margin Active)")
        last_signal_time = {}
        
        while self.running:
            try:
                if self.paused:
                    await asyncio.sleep(1)
                    continue
                
                now = time.time()
                time_remaining = self.selected_timeframe - (now % self.selected_timeframe)
                
                # Check for 3-second lead time
                if 1.0 <= time_remaining <= 4.0:
                    for symbol in self.selected_symbols:
                        # Prevent duplicate signals for the same candle
                        current_candle_start = int(now // self.selected_timeframe) * self.selected_timeframe
                        key = f"{symbol}_{current_candle_start}"
                        
                        if key in last_signal_time:
                            continue
                        
                        # Get historical data
                        history = self.stream.get_candle_history(
                            symbol,
                            self.selected_timeframe,
                            count=50
                        )
                        
                        if not history or len(history) < 20:
                            continue
                        
                        # Get current forming candle
                        current = self.simulated_feed.get_current_candle(symbol)
                        if not current:
                            # Try to use last candle from history if simulated feed is not used
                            current = history[-1]

                        # Generate signal
                        signal = self.signal_engine.generate_signal(
                            history[:-1], # Closed candles
                            current,      # Nearly closed candle
                            symbol,
                            self.selected_timeframe
                        )
                        
                        if signal:
                            last_signal_time[key] = now
                            self.log_message(
                                f"📊 {symbol} | {signal['direction']} | "
                                f"Conf: {signal['confidence']:.0%} | "
                                f"Quality: {signal['quality']}"
                            )
                            self.root.after(0, self.add_signal, signal)
                
                # High precision sleep
                await asyncio.sleep(0.5)
                
            except Exception as e:
                self.log_message(f"❌ Signal checker error: {e}")
                await asyncio.sleep(2)
    
    async def _generate_simulated_history(self, symbol: str):
        """Generate simulated historical candles when Quotex doesn't provide enough"""
        import random
        
        base_price = self.simulated_feed.base_prices.get(symbol, 1.0)
        daily_vol = self.simulated_feed.volatility.get(symbol, 0.005)
        
        # Generate 50 historical candles
        candles = []
        current_price = base_price
        current_time = time.time() - (50 * self.selected_timeframe)
        
        for i in range(50):
            # Random price movement
            change = random.gauss(0, daily_vol / 10)
            current_price += change
            
            candle = {
                'timestamp': current_time,
                'open': current_price,
                'high': current_price + abs(random.gauss(0, daily_vol / 20)),
                'low': current_price - abs(random.gauss(0, daily_vol / 20)),
                'close': current_price + random.gauss(0, daily_vol / 30),
                'volume': random.randint(100, 1000),
                'ticks': 60
            }
            
            candles.append(candle)
            current_time += self.selected_timeframe
        
        # Store in stream
        self.stream.candles[symbol] = candles
        self.log_message(f"✅ Generated {len(candles)} simulated candles for {symbol}")
    
    def add_signal(self, signal: dict):
        """Add signal to dashboard"""
        self.signals_history.append(signal)
        
        # Update stats
        total = len(self.signals_history)
        calls = sum(1 for s in self.signals_history if s['direction'] == 'CALL')
        puts = sum(1 for s in self.signals_history if s['direction'] == 'PUT')
        
        self.total_label.configure(text=f"Total: {total}")
        self.call_label.configure(text=f"CALL: {calls}")
        self.put_label.configure(text=f"PUT: {puts}")
        
        # Update accuracy
        stats = self.signal_engine.get_stats()
        if stats['total_signals'] > 0:
            self.accuracy_label.configure(text=f"Accuracy: {stats['accuracy']:.1%}")
        
        # Add to table
        row_frame = ctk.CTkFrame(self.signals_scroll)
        row_frame.pack(fill="x", pady=1)
        
        # Colors
        signal_color = "green" if signal['direction'] == 'CALL' else "red"
        quality_colors = {
            'AAA+': '#00ff00', 'AAA': '#00cc00', 'AA+': '#00ff88', 'AA': '#00cc66',
            'A+': '#66ff33', 'A': '#99ff66', 'B': '#ffcc00', 'C': '#ff6600'
        }
        quality_color = quality_colors.get(signal['quality'], 'white')
        
        # Time
        ctk.CTkLabel(row_frame, text=signal['timestamp'][-8:], font=ctk.CTkFont(size=11), width=80).pack(side="left", padx=2)
        
        # Symbol
        ctk.CTkLabel(row_frame, text=signal['symbol'], font=ctk.CTkFont(size=11), width=120).pack(side="left", padx=2)
        
        # Timeframe
        ctk.CTkLabel(row_frame, text=f"{signal['timeframe']}s", font=ctk.CTkFont(size=11), width=60).pack(side="left", padx=2)
        
        # Signal
        ctk.CTkLabel(row_frame, text=signal['direction'], font=ctk.CTkFont(size=11, weight="bold"), text_color=signal_color, width=70).pack(side="left", padx=2)
        
        # Quality
        ctk.CTkLabel(row_frame, text=signal['quality'], font=ctk.CTkFont(size=11, weight="bold"), text_color=quality_color, width=70).pack(side="left", padx=2)
        
        # Confidence
        ctk.CTkLabel(row_frame, text=f"{signal['confidence']:.1%}", font=ctk.CTkFont(size=11), width=80).pack(side="left", padx=2)
        
        # Price
        ctk.CTkLabel(row_frame, text=f"{signal['current_price']:.5f}", font=ctk.CTkFont(size=11), width=90).pack(side="left", padx=2)
        
        # Reasons
        reasons = ', '.join(signal['reasons'][:3])
        ctk.CTkLabel(row_frame, text=reasons, font=ctk.CTkFont(size=10), width=400).pack(side="left", padx=2)
    
    def on_stopped(self):
        """Callback when stopped"""
        self.running = False
        self.status_label.configure(text="⚫ Status: Stopped", text_color="white")
        self.btn_start.configure(state="normal")
        self.btn_pause.configure(state="disabled", text="⏸ Pause")
        self.btn_stop.configure(state="disabled")
    
    def log_message(self, message: str):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{timestamp}] {message}\n")
        self.log_text.see("end")
    
    def run(self):
        """Run the dashboard"""
        self.root.mainloop()


if __name__ == "__main__":
    app = TradingDashboard()
    app.run()
