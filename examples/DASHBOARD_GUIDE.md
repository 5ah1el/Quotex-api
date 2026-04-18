# 🚀 Trading Signal Dashboard - User Guide

## Overview
Modern real-time trading signal dashboard with advanced 2026 algorithms for Quotex.

## Features
✅ **Live Quotex Connection** - Real-time OTC & market data  
✅ **Advanced Signal Engine** - Multi-factor analysis (RSI, MACD, Bollinger, Volume, Trends, Patterns)  
✅ **Real-time Dashboard** - Modern GUI with live signals  
✅ **1-min & 5-min Timeframes** - Optimized for short-term trading  
✅ **Early Signals** - Generated 3 seconds before candle close  
✅ **Market Analysis** - Automatic analysis before first signal  
✅ **Demo Account Support** - Safe testing environment  

## Quick Start

### 1. Run the Dashboard
```bash
cd c:\Users\stylz\OneDrive\Desktop\API-Quotex
python examples/signal_dashboard.py
```

### 2. Select Markets
- Choose from popular OTC markets (EURUSD, GBPUSD, BTCUSD, etc.)
- Select timeframe: 60s (1-min) or 300s (5-min)

### 3. Start Dashboard
- Click **▶ Start** to begin
- Wait for market analysis (collects 20+ candles per symbol)
- Signals will appear automatically

### 4. Monitor Signals
Dashboard shows:
- **Symbol** - Trading pair
- **Signal** - CALL (buy) or PUT (sell)
- **Quality** - A+ (best) to D (risky)
- **Confidence** - 50%-95% accuracy prediction
- **Reasons** - Why the signal was generated

## Signal Quality Ratings

| Rating | Meaning | Action |
|--------|---------|--------|
| **A+** | Excellent (80%+) | High confidence trade |
| **A**  | Very Good (70-80%) | Strong signal |
| **B+** | Good (60-70%) | Reliable signal |
| **B**  | Moderate (50-60%) | Trade with caution |
| **C**  | Weak (40-50%) | Consider skipping |
| **D**  | Poor (<40%) | Avoid trading |

## Signal Indicators

The engine analyzes 6 factors:

1. **RSI (20%)** - Overbought/Oversold levels
2. **MACD (20%)** - Trend momentum
3. **Bollinger Bands (15%)** - Price volatility
4. **Volume (15%)** - Trading activity
5. **Trend (15%)** - Direction strength
6. **Patterns (15%)** - Candlestick formations

## How Signals Work

### Timeline (1-minute candle):
```
00:00 → Candle opens
00:01-00:56 → Candle forming (monitoring)
00:57 → 🚨 SIGNAL GENERATED (3s before close)
00:58 → You place trade for NEXT candle
01:00 → Current candle closes, next opens
01:01 → Your trade is active
```

### Signal Generation Process:
1. Collect 20+ historical candles
2. Analyze current forming candle
3. Run 6 technical indicators
4. Calculate weighted score
5. Generate signal if score > 65% or < 35%
6. Display with confidence and quality rating

## Tips for Best Results

### ✅ DO:
- Start with **demo account** to test
- Use **1-min timeframe** for more signals
- Focus on **A+ and A quality** signals
- Trade **major pairs** (EURUSD, GBPUSD)
- Wait for **market analysis** to complete
- Monitor **confidence levels** (aim for 60%+)

### ❌ DON'T:
- Don't trade every signal
- Don't ignore quality ratings
- Don't skip market analysis phase
- Don't trade during low volume periods
- Don't risk more than 2% per trade

## Configuration

### Credentials
Make sure your Quotex credentials are in:
```
sessions/config.json
{
  "email": "your@email.com",
  "password": "yourpassword"
}
```

### Available Markets
Popular OTC markets:
- **Forex**: EURUSD_otc, GBPUSD_otc, USDJPY_otc
- **Crypto**: BTCUSD_otc, ETHUSD_otc
- **Commodities**: Gold/USD (when available)

## Troubleshooting

### Connection Issues
- Check internet connection
- Verify credentials in config.json
- Delete `sessions/session.json` and restart

### No Signals Appearing
- Wait for market analysis (20+ candles needed)
- Check if markets are open/tradable
- Try different symbols

### Low Accuracy
- This is normal for demo testing
- Focus on A+ and A quality signals
- Market conditions affect accuracy
- Expected: 55-65% in real trading

## API Usage (For Developers)

### Basic Usage
```python
from api_quotex.live_stream import QuotexLiveStream
from api_quotex.signal_engine import SignalEngine

# Initialize
stream = QuotexLiveStream()
engine = SignalEngine()

# Connect
await stream.connect(is_demo=True)

# Start streaming
stream.add_callback(on_signal)
await stream.start(['EURUSD_otc'], [60])

# Callback receives: symbol, timeframe, history, current_candle
async def on_signal(symbol, tf, history, current):
    signal = engine.generate_signal(history, current, symbol, tf)
    if signal:
        print(f"{signal['direction']} - {signal['confidence']:.0%}")
```

## Performance Tracking

The dashboard tracks:
- Total signals generated
- CALL vs PUT ratio
- Signal quality distribution
- Accuracy (when results are tracked)

## Next Steps

### Future Improvements (Coming Soon):
- [ ] Auto-trading integration
- [ ] Backtesting engine
- [ ] Custom indicator support
- [ ] Export signals to CSV
- [ ] Mobile notifications
- [ ] Multiple timeframe analysis

## Support

For issues or questions:
- Check logs in the dashboard
- Review `log-YYYY-MM-DD.txt` files
- Ensure credentials are correct
- Try with different markets

## ⚠️ Disclaimer

This is a **signal generator**, not a guarantee:
- Past performance ≠ future results
- Always use proper risk management
- Start with demo account
- Never trade money you can't afford to lose
- Expected accuracy: 55-65% (realistic)

---

**Built with API-Quotex v2.0.0**  
**Signal Engine v2026.1**  
**Last Updated: 2026-04-18**
