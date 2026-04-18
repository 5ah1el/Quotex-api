# -*- coding: utf-8 -*-
"""
Terminal-based Trading Bot - 2026 Advanced Edition
Uses the improved SignalEngine to detect high-probability trades.
"""

import asyncio
import time
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.live import Live
from rich.layout import Layout
from rich import print as rprint

from api_quotex.client import AsyncQuotexClient, OrderDirection
from api_quotex.signal_engine import SignalEngine
from api_quotex.login import get_ssid
from api_quotex.utils import format_timeframe

# Configuration
SYMBOLS = ["EURUSD_otc", "GBPUSD_otc", "USDJPY_otc", "AUDUSD_otc", "USDCAD_otc", "BTCUSD_otc"]
TIMEFRAME = 60  # 1 minute
TRADE_AMOUNT = 1.0
MIN_QUALITY = "A"  # Minimum quality to place a trade

console = Console()

class TerminalBot:
    def __init__(self):
        self.client = None
        self.signal_engine = SignalEngine()
        self.signals = []
        self.running = True
        self.start_time = time.time()
        self.trades = []
        self.balance = 0.0
        self.is_demo = True

    async def connect(self):
        rprint("[yellow]Attempting to login and connect...[/yellow]")
        success, session_data = await get_ssid(is_demo=True)
        if not success:
            rprint("[red]Login failed![/red]")
            return False
        
        ssid = session_data.get("ssid") or session_data.get("token")
        self.is_demo = session_data.get("is_demo", True)
        self.client = AsyncQuotexClient(ssid=ssid, is_demo=self.is_demo)
        
        if await self.client.connect():
            bal_obj = await self.client.get_balance()
            self.balance = bal_obj.balance
            rprint(f"[green]Connected! Account Balance: ${self.balance:.2f} ({'Demo' if self.is_demo else 'Live'})[/green]")
            return True
        return False

    def generate_dashboard(self) -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        # Header
        uptime = str(datetime.now() - datetime.fromtimestamp(self.start_time)).split('.')[0]
        header_table = Table.grid(expand=True)
        header_table.add_column(justify="left")
        header_table.add_column(justify="right")
        header_table.add_row(
            f"[bold cyan]API-Quotex Bot v2.0[/bold cyan] | [green]Status: Running[/green]",
            f"[bold white]Balance: ${self.balance:.2f}[/bold white] | [bold yellow]Uptime: {uptime}[/bold yellow]"
        )
        layout["header"].update(Panel(header_table, style="blue"))

        # Main - Signals Table
        signal_table = Table(title="[bold magenta]Live Signals & Analysis[/bold magenta]", expand=True)
        signal_table.add_column("Time", width=10)
        signal_table.add_column("Symbol", width=15)
        signal_table.add_column("Signal", width=10)
        signal_table.add_column("Conf", width=10)
        signal_table.add_column("Quality", width=10)
        signal_table.add_column("Reasoning")

        for sig in self.signals[-10:]:
            color = "green" if sig['direction'] == "CALL" else "red"
            signal_table.add_row(
                sig['timestamp'][-8:],
                sig['symbol'],
                f"[{color}]{sig['direction']}[/{color}]",
                f"{sig['confidence']:.1%}",
                f"[bold]{sig['quality']}[/bold]",
                ", ".join(sig['reasons'][:2])
            )
        layout["main"].update(signal_table)

        # Footer
        footer_text = f"[bold white]Tracking {len(SYMBOLS)} markets at {TIMEFRAME}s timeframe. Press Ctrl+C to stop.[/bold white]"
        layout["footer"].update(Panel(footer_text, style="blue"))
        
        return layout

    async def run(self):
        if not await self.connect():
            return

        # Fetch initial candles
        rprint("[yellow]Fetching historical data for analysis...[/yellow]")
        for symbol in SYMBOLS:
            await self.client.get_candles_dataframe(symbol, TIMEFRAME, count=50)
        
        rprint("[green]Data loaded. Starting monitoring loop with 3s Safety Margin...[/green]")
        last_processed_candle_time = {}

        with Live(self.generate_dashboard(), refresh_per_second=1) as live:
            while self.running:
                try:
                    now = time.time()
                    time_remaining = TIMEFRAME - (now % TIMEFRAME)
                    
                    # 3-second lead time for safety margin
                    if 1.0 <= time_remaining <= 4.0:
                        for symbol in SYMBOLS:
                            # Avoid duplicate processing for the same candle
                            current_candle_start = int(now // TIMEFRAME) * TIMEFRAME
                            if last_processed_candle_time.get(symbol) == current_candle_start:
                                continue

                            # Get data
                            history = await self.client.get_candles(symbol, TIMEFRAME, count=50)
                            if not history or len(history) < 30:
                                continue
                                
                            # Analysis
                            signal = self.signal_engine.generate_signal(
                                history[:-1], 
                                history[-1], 
                                symbol, 
                                TIMEFRAME
                            )
                            
                            if signal:
                                self.signals.append(signal)
                                last_processed_candle_time[symbol] = current_candle_start
                                
                                # Auto-trading logic
                                if self.should_trade(signal):
                                    await self.place_trade(signal)
                    
                    # Update balance periodically (every minute)
                    if int(now) % 60 == 0:
                        bal_obj = await self.client.get_balance()
                        self.balance = bal_obj.balance

                    live.update(self.generate_dashboard())
                    await asyncio.sleep(0.5) # High precision check
                    
                except Exception:
                    continue

    def should_trade(self, signal) -> bool:
        # Avoid duplicate trades for the same candle
        last_trades = [t for t in self.trades if t['symbol'] == signal['symbol']]
        if last_trades:
            last_trade_time = datetime.fromisoformat(last_trades[-1]['timestamp'])
            sig_time = datetime.fromisoformat(signal['timestamp'])
            if (sig_time - last_trade_time).total_seconds() < TIMEFRAME:
                return False
        
        # Check quality
        quality_map = {"AAA+": 7, "AAA": 6, "AA+": 5, "AA": 4, "A+": 3, "A": 2, "B": 1, "C": 0}
        return quality_map.get(signal['quality'], 0) >= quality_map.get(MIN_QUALITY, 2)

    async def place_trade(self, signal):
        try:
            direction = OrderDirection.CALL if signal['direction'] == "CALL" else OrderDirection.PUT
            order = await self.client.place_order(
                asset=signal['symbol'],
                amount=TRADE_AMOUNT,
                direction=direction,
                duration=TIMEFRAME
            )
            
            trade_info = {
                'symbol': signal['symbol'],
                'timestamp': signal['timestamp'],
                'order_id': order.order_id,
                'direction': signal['direction'],
                'status': 'OPEN'
            }
            self.trades.append(trade_info)
            
            # Start background task to check result
            asyncio.create_task(self.check_trade_result(order.order_id, trade_info))
            
        except Exception:
            pass

    async def check_trade_result(self, order_id, trade_info):
        try:
            # Wait for trade to expire + small buffer
            await asyncio.sleep(TIMEFRAME + 2)
            profit, status = await self.client.check_win(order_id)
            trade_info['status'] = status.upper()
            trade_info['profit'] = profit
            
            # Update local balance
            self.balance += profit
        except Exception:
            trade_info['status'] = "ERROR"

if __name__ == "__main__":
    bot = TerminalBot()
    try:
        asyncio.run(bot.run())
    except KeyboardInterrupt:
        rprint("\n[red]Bot stopped by user.[/red]")
