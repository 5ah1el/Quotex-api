# -*- coding: utf-8 -*-
import asyncio
import time
from datetime import datetime
from api_quotex.client import AsyncQuotexClient, OrderDirection
from api_quotex.signal_engine import SignalEngine
from api_quotex.login import get_ssid
from rich import print as rprint

SYMBOLS = ["EURUSD_otc", "GBPUSD_otc", "USDJPY_otc"]
TIMEFRAME = 60
MIN_QUALITY = "A"

async def main():
    print("Starting Simple Terminal Bot...", flush=True)
    
    # 1. Login
    success, session_data = await get_ssid(is_demo=True)
    if not success:
        print("Login failed!", flush=True)
        return
    
    ssid = session_data.get("ssid") or session_data.get("token")
    client = AsyncQuotexClient(ssid=ssid, is_demo=True)
    engine = SignalEngine()
    
    # 2. Connect
    print("Connecting to WebSocket...", flush=True)
    if not await client.connect():
        print("WebSocket connection failed!", flush=True)
        return
        
    bal = await client.get_balance()
    print(f"Connected! Balance: ${bal.balance:.2f} (Demo)", flush=True)
    
    # Pre-fetch assets to ensure they are valid
    available_assets = await client.get_available_assets()
    active_symbols = [s for s in SYMBOLS if s in available_assets and available_assets[s].get('is_open')]
    
    if not active_symbols:
        print("No selected assets are currently open. Monitoring all open OTC assets instead.", flush=True)
        active_symbols = [s for s, info in available_assets.items() if info.get('is_otc') and info.get('is_open')][:5]

    print(f"Monitoring: {', '.join(active_symbols)}", flush=True)

    # 3. Loop
    print(f"Entering main loop with 3s Safety Margin at {TIMEFRAME}s timeframe...", flush=True)
    last_processed_candle_time = {}

    while True:
        try:
            # Calculate time remaining in current candle
            now = time.time()
            time_passed = now % TIMEFRAME
            time_remaining = TIMEFRAME - time_passed
            
            # We want to check when time_remaining is between 3.5 and 2 seconds
            if 1.0 <= time_remaining <= 4.0:
                for symbol in active_symbols:
                    # Check if we already processed this candle for this symbol
                    current_candle_start = int(now // TIMEFRAME) * TIMEFRAME
                    if last_processed_candle_time.get(symbol) == current_candle_start:
                        continue

                    # Fetch data
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] Checking {symbol} (Safety Margin: {time_remaining:.1f}s left)...", flush=True)
                    history = await client.get_candles(symbol, TIMEFRAME, count=50)
                    
                    if not history or len(history) < 30:
                        continue
                    
                    # Analyze - current candle is the last one forming
                    # We pass history[:-1] as closed candles and history[-1] as the one nearly closing
                    signal = engine.generate_signal(history[:-1], history[-1], symbol, TIMEFRAME)
                    
                    if signal:
                        direction = signal['direction']
                        quality = signal['quality']
                        conf = signal['confidence']
                        reasons = ", ".join(signal['reasons'][:2])
                        
                        print(f"   >>> {symbol:12} | {direction:4} | Quality: {quality:4} | Conf: {conf:.0%} | {reasons}", flush=True)
                        
                        # Auto-trade on high quality signals
                        if quality in ["AAA+", "AAA", "AA+", "AA", "A+", "A"]:
                            print(f"   ⚡ EXECUTING TRADE (Safety Margin Entry)...", flush=True)
                            try:
                                order = await client.place_order(
                                    asset=symbol,
                                    amount=1.0,
                                    direction=OrderDirection.CALL if direction == "CALL" else OrderDirection.PUT,
                                    duration=TIMEFRAME
                                )
                                print(f"   Order ID: {order.order_id} | Status: {order.status.value}", flush=True)
                            except Exception as e:
                                print(f"   Order failed: {e}", flush=True)
                        
                        # Mark as processed
                        last_processed_candle_time[symbol] = current_candle_start
            
            # Sleep briefly to avoid high CPU but maintain precision
            await asyncio.sleep(0.5)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error in loop: {e}", flush=True)
            await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(main())
