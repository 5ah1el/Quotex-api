# -*- coding: utf-8 -*-
"""
Advanced Signal Engine - 2026 Modern Trading Algorithms
Analyzes market patterns and generates high-probability trading signals
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from collections import deque


class SignalEngine:
    """Advanced signal generator using modern 2026 trading algorithms"""
    
    def __init__(self, config=None):
        self.config = config or {}
        self.signal_history = deque(maxlen=1000)
        self.performance_stats = {
            'total_signals': 0,
            'correct_predictions': 0,
            'accuracy': 0.0,
            'win_streak': 0,
            'current_streak': 0
        }
        
        # Algorithm weights (optimized for 1-min and 5-min timeframes)
        self.weights = {
            'rsi': 0.15,
            'macd': 0.15,
            'bollinger': 0.10,
            'stochastic': 0.15,
            'adx': 0.10,
            'volume': 0.10,
            'trend': 0.15,
            'pattern': 0.10
        }
    
    def analyze_market(self, candles: List[dict], symbol: str, timeframe: int) -> Optional[dict]:
        """
        Comprehensive market analysis - call this before generating signals
        Returns market state and conditions
        """
        if len(candles) < 30:
            return None
        
        analysis = {
            'symbol': symbol,
            'timeframe': timeframe,
            'timestamp': datetime.now().isoformat(),
            'trend': self._detect_trend(candles),
            'momentum': self._calculate_momentum(candles),
            'volatility': self._calculate_volatility(candles),
            'volume_profile': self._analyze_volume(candles),
            'support_resistance': self._find_support_resistance(candles),
            'market_regime': self._classify_market_regime(candles),
            'candlestick_patterns': self._detect_patterns(candles),
            'adx': self._calculate_adx(candles),
            'stochastic': self._calculate_stochastic(candles)
        }
        
        return analysis
    
    def generate_signal(self, candles: List[dict], current_candle: dict, 
                       symbol: str, timeframe: int) -> Optional[dict]:
        """
        Generate trading signal using multi-factor analysis
        Optimized for 1-min and 5-min timeframes
        """
        # Safety checks
        if not candles or len(candles) < 30:
            return None
        
        if not current_candle:
            return None
        
        # Validate candle data
        try:
            # Check if candles have required fields
            required_fields = ['open', 'high', 'low', 'close']
            for field in required_fields:
                if field not in current_candle:
                    return None
                
                # Check last historical candle
                if not candles[-1] or field not in candles[-1]:
                    return None
        except (IndexError, KeyError, TypeError):
            return None
        
        # Determine Market Regime first to adjust weights
        adx_info = self._calculate_adx(candles)
        adx_value = adx_info['adx']
        
        # Adjust weights based on trend strength (ADX)
        current_weights = self.weights.copy()
        if adx_value > 25:
            # Trending market - favor trend and MACD
            current_weights['trend'] += 0.10
            current_weights['macd'] += 0.05
            current_weights['rsi'] -= 0.05
            current_weights['stochastic'] -= 0.10
        else:
            # Ranging market - favor RSI and Stochastic
            current_weights['rsi'] += 0.10
            current_weights['stochastic'] += 0.10
            current_weights['trend'] -= 0.10
            current_weights['macd'] -= 0.10

        # Run all analyses
        rsi_score = self._calculate_rsi_score(candles, current_candle)
        macd_score = self._calculate_macd_score(candles)
        bollinger_score = self._calculate_bollinger_score(candles, current_candle)
        stochastic_score = self._calculate_stochastic_score(candles, current_candle)
        volume_score = self._calculate_volume_score(candles)
        trend_score = self._calculate_trend_score(candles)
        pattern_score = self._calculate_pattern_score(candles, current_candle)
        adx_score = 0.5 + (0.5 * (adx_info['plus_di'] - adx_info['minus_di']) / 100) if adx_value > 20 else 0.5
        
        # Weighted combination
        total_score = (
            rsi_score * current_weights['rsi'] +
            macd_score * current_weights['macd'] +
            bollinger_score * current_weights['bollinger'] +
            stochastic_score * current_weights['stochastic'] +
            adx_score * current_weights['adx'] +
            volume_score * current_weights['volume'] +
            trend_score * current_weights['trend'] +
            pattern_score * current_weights['pattern']
        )
        
        # Debug: Print scores and price info
        price_change = current_candle.get('close', 0) - candles[-1].get('close', 0) if candles else 0
        
        # Determine signal with dynamic thresholds based on volatility (ATR)
        atr = self._calculate_atr(candles)
        volatility_factor = min(atr / current_candle.get('close', 1) * 1000, 0.05)
        
        upper_threshold = 0.60 + volatility_factor
        lower_threshold = 0.40 - volatility_factor

        if total_score > upper_threshold:
            direction = 'CALL'
            confidence = min(0.60 + (total_score - upper_threshold) * 2.5, 0.98)
        elif total_score < lower_threshold:
            direction = 'PUT'
            confidence = min(0.60 + (lower_threshold - total_score) * 2.5, 0.98)
        else:
            return None
        
        # Quality rating
        quality = self._rate_quality(confidence, [rsi_score, macd_score, bollinger_score, stochastic_score])
        
        # Risk assessment
        risk_level = self._assess_risk(candles, current_candle)
        
        signal = {
            'symbol': symbol,
            'timeframe': timeframe,
            'direction': direction,
            'confidence': confidence,
            'quality': quality,
            'risk_level': risk_level,
            'timestamp': datetime.now().isoformat(),
            'current_price': current_candle.get('close', 0),
            'indicators': {
                'rsi': self._get_rsi_value(candles),
                'macd_histogram': self._get_macd_histogram(candles),
                'stochastic': self._calculate_stochastic(candles)['k'],
                'adx': adx_value,
                'trend_strength': abs(trend_score)
            },
            'reasons': self._generate_reasons(
                rsi_score, macd_score, bollinger_score, 
                volume_score, trend_score, pattern_score,
                direction
            )
        }
        
        self.signal_history.append(signal)
        self.performance_stats['total_signals'] += 1
        
        return signal
    
    def _calculate_rsi_score(self, candles: List[dict], current: dict) -> float:
        """RSI-based signal score (0-1) using Wilder's Smoothing"""
        rsi = self._calculate_rsi(candles, period=14)
        
        if rsi < 30:
            return 0.90  # Extremely Oversold
        elif rsi < 40:
            return 0.70  # Oversold
        elif rsi > 70:
            return 0.10  # Extremely Overbought
        elif rsi > 60:
            return 0.30  # Overbought
        else:
            return 0.5   # Neutral
    
    def _calculate_rsi(self, candles: List[dict], period: int = 14) -> float:
        """Calculate RSI using Wilder's Smoothing (MMA)"""
        if len(candles) < period + 1:
            return 50.0
        
        closes = [c['close'] for c in candles]
        deltas = np.diff(closes)
        
        gain = np.where(deltas > 0, deltas, 0)
        loss = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gain[:period])
        avg_loss = np.mean(loss[:period])
        
        for i in range(period, len(deltas)):
            avg_gain = (avg_gain * (period - 1) + gain[i]) / period
            avg_loss = (avg_loss * (period - 1) + loss[i]) / period
            
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def _calculate_stochastic(self, candles: List[dict], period: int = 14, k_period: int = 3, d_period: int = 3) -> dict:
        """Calculate Stochastic Oscillator (%K, %D)"""
        if len(candles) < period + k_period + d_period:
            return {'k': 50.0, 'd': 50.0}
            
        closes = [c['close'] for c in candles]
        highs = [c['high'] for c in candles]
        lows = [c['low'] for c in candles]
        
        k_values = []
        for i in range(len(closes) - period + 1):
            window_high = max(highs[i:i+period])
            window_low = min(lows[i:i+period])
            if window_high == window_low:
                k_values.append(50.0)
            else:
                k = 100 * (closes[i+period-1] - window_low) / (window_high - window_low)
                k_values.append(k)
        
        # Smooth %K
        k_smoothed = self._calculate_sma(k_values, k_period)
        # Calculate %D (SMA of %K)
        d_values = self._calculate_sma(k_smoothed, d_period)
        
        return {'k': k_smoothed[-1], 'd': d_values[-1]}

    def _calculate_stochastic_score(self, candles: List[dict], current: dict) -> float:
        """Stochastic Oscillator signal score (0-1)"""
        stoch = self._calculate_stochastic(candles)
        k, d = stoch['k'], stoch['d']
        
        if k < 20 and k > d: # Oversold + Bullish Crossover
            return 0.85
        elif k > 80 and k < d: # Overbought + Bearish Crossover
            return 0.15
        elif k < 20:
            return 0.70
        elif k > 80:
            return 0.30
        return 0.5

    def _calculate_adx(self, candles: List[dict], period: int = 14) -> dict:
        """Calculate Average Directional Index (ADX)"""
        if len(candles) < period * 2:
            return {'adx': 0.0, 'plus_di': 0.0, 'minus_di': 0.0}
            
        highs = np.array([c['high'] for c in candles])
        lows = np.array([c['low'] for c in candles])
        closes = np.array([c['close'] for c in candles])
        
        tr = np.zeros(len(candles))
        plus_dm = np.zeros(len(candles))
        minus_dm = np.zeros(len(candles))
        
        for i in range(1, len(candles)):
            tr[i] = max(highs[i] - lows[i], abs(highs[i] - closes[i-1]), abs(lows[i] - closes[i-1]))
            up_move = highs[i] - highs[i-1]
            down_move = lows[i-1] - lows[i]
            
            if up_move > down_move and up_move > 0:
                plus_dm[i] = up_move
            if down_move > up_move and down_move > 0:
                minus_dm[i] = down_move
                
        # Wilder's smoothing
        atr_data = self._wilder_smoothing(tr, period)
        plus_di_data = 100 * self._wilder_smoothing(plus_dm, period) / np.where(atr_data == 0, 1, atr_data)
        minus_di_data = 100 * self._wilder_smoothing(minus_dm, period) / np.where(atr_data == 0, 1, atr_data)
        
        dx = 100 * np.abs(plus_di_data - minus_di_data) / np.where((plus_di_data + minus_di_data) == 0, 1, (plus_di_data + minus_di_data))
        adx_data = self._wilder_smoothing(dx, period)
        
        return {'adx': adx_data[-1], 'plus_di': plus_di_data[-1], 'minus_di': minus_di_data[-1]}

    def _wilder_smoothing(self, data: np.ndarray, period: int) -> np.ndarray:
        smoothed = np.zeros(len(data))
        if len(data) <= period:
            return smoothed
        smoothed[period] = np.mean(data[1:period+1])
        for i in range(period + 1, len(data)):
            smoothed[i] = (smoothed[i-1] * (period - 1) + data[i]) / period
        return smoothed

    def _calculate_atr(self, candles: List[dict], period: int = 14) -> float:
        """Calculate Average True Range (ATR)"""
        if len(candles) < period + 1:
            return 0.0
        tr = []
        for i in range(1, len(candles)):
            h, l, pc = candles[i]['high'], candles[i]['low'], candles[i-1]['close']
            tr.append(max(h - l, abs(h - pc), abs(l - pc)))
        return sum(tr[-period:]) / period

    def _calculate_sma(self, data: List[float], period: int) -> List[float]:
        """Simple Moving Average helper"""
        if len(data) < period:
            return [data[-1]] * len(data)
        sma = []
        for i in range(len(data) - period + 1):
            sma.append(sum(data[i:i+period]) / period)
        return sma
    
    def _calculate_macd_score(self, candles: List[dict]) -> float:
        """MACD-based signal score (0-1)"""
        closes = [c['close'] for c in candles]
        ema_fast = self._calculate_ema(closes, 12)
        ema_slow = self._calculate_ema(closes, 26)
        
        if not ema_fast or not ema_slow or len(ema_fast) == 0 or len(ema_slow) == 0:
            return 0.5
        
        # Ensure we use the same length (use the shorter one)
        min_len = min(len(ema_fast), len(ema_slow))
        ema_fast = ema_fast[-min_len:]
        ema_slow = ema_slow[-min_len:]
        
        macd_line = ema_fast[-1] - ema_slow[-1]
        
        # Calculate MACD histogram safely
        try:
            macd_values = [ema_fast[i] - ema_slow[i] for i in range(min_len)]
            signal_line = self._calculate_ema(macd_values, 9)
            
            if not signal_line or len(signal_line) == 0:
                return 0.5
            
            histogram = macd_line - signal_line[-1]
            
            # Normalize to 0-1 range
            if abs(macd_line) < 0.00001:  # Avoid division by zero
                return 0.5
            
            if histogram > 0:
                return min(0.5 + (histogram / abs(macd_line)) * 2, 1.0)
            else:
                return max(0.5 - (abs(histogram) / abs(macd_line)) * 2, 0.0)
        except Exception:
            return 0.5
    
    def _calculate_ema(self, prices: List[float], period: int) -> List[float]:
        """Calculate Exponential Moving Average"""
        if len(prices) < period:
            return []
        
        multiplier = 2 / (period + 1)
        ema = [sum(prices[:period]) / period]
        
        for price in prices[period:]:
            ema.append((price - ema[-1]) * multiplier + ema[-1])
        
        return ema
    
    def _calculate_bollinger_score(self, candles: List[dict], current: dict) -> float:
        """Bollinger Bands signal score (0-1)"""
        if len(candles) < 20:
            return 0.5
        
        closes = [c['close'] for c in candles[-20:]]
        sma = sum(closes) / 20
        std_dev = np.std(closes)
        
        if std_dev == 0:
            return 0.5
        
        upper_band = sma + (2 * std_dev)
        lower_band = sma - (2 * std_dev)
        current_price = current.get('close', closes[-1])
        
        # Position relative to bands
        if current_price <= lower_band:
            return 0.85  # Below lower band - buy signal
        elif current_price >= upper_band:
            return 0.15  # Above upper band - sell signal
        else:
            # Normalize position between bands
            position = (current_price - lower_band) / (upper_band - lower_band)
            return 1 - position  # Invert: lower = bullish, higher = bearish
    
    def _calculate_volume_score(self, candles: List[dict]) -> float:
        """Volume analysis score (0-1)"""
        if len(candles) < 20:
            return 0.5
        
        volumes = [c.get('volume', 0) for c in candles[-20:]]
        avg_volume = sum(volumes) / 20
        
        if avg_volume == 0:
            return 0.5
        
        recent_volume = volumes[-1]
        volume_ratio = recent_volume / avg_volume
        
        # High volume confirms trend
        if volume_ratio > 1.5:
            closes = [c['close'] for c in candles[-5:]]
            if closes[-1] > closes[0]:
                return 0.75  # High volume + uptrend
            else:
                return 0.25  # High volume + downtrend
        else:
            return 0.5  # Normal volume
    
    def _calculate_trend_score(self, candles: List[dict]) -> float:
        """Trend strength and direction score (0-1)"""
        if len(candles) < 20:
            return 0.5
        
        closes = [c['close'] for c in candles[-20:]]
        
        # Multiple timeframe trend analysis
        short_ema = self._calculate_ema(closes, 5)
        long_ema = self._calculate_ema(closes, 10)
        
        if not short_ema or not long_ema:
            return 0.5
        
        # Trend direction
        if short_ema[-1] > long_ema[-1]:
            # Uptrend
            strength = min(abs(short_ema[-1] - long_ema[-1]) / closes[-1] * 1000, 1.0)
            return 0.5 + (strength * 0.5)
        else:
            # Downtrend
            strength = min(abs(short_ema[-1] - long_ema[-1]) / closes[-1] * 1000, 1.0)
            return 0.5 - (strength * 0.5)
    
    def _calculate_pattern_score(self, candles: List[dict], current: dict) -> float:
        """Candlestick pattern recognition score (0-1)"""
        if len(candles) < 5:
            return 0.5
        
        scores = []
        
        # Bullish patterns
        if self._is_bullish_engulfing(candles[-2], candles[-1]):
            scores.append(0.85)
        if self._is_hammer(candles[-1]):
            scores.append(0.75)
        if self._is_morning_star(candles[-3], candles[-2], candles[-1]):
            scores.append(0.90)
        if self._is_tweezer_bottom(candles[-2], candles[-1]):
            scores.append(0.80)
            
        # Bearish patterns
        if self._is_bearish_engulfing(candles[-2], candles[-1]):
            scores.append(0.15)
        if self._is_shooting_star(candles[-1]):
            scores.append(0.25)
        if self._is_evening_star(candles[-3], candles[-2], candles[-1]):
            scores.append(0.10)
        if self._is_tweezer_top(candles[-2], candles[-1]):
            scores.append(0.20)
        
        # Neutral patterns
        if self._is_doji(candles[-1]):
            scores.append(0.5)
            
        if scores:
            return np.mean(scores)
        
        return 0.5

    def _is_doji(self, candle: dict) -> bool:
        body = abs(candle['close'] - candle['open'])
        range_val = candle['high'] - candle['low']
        return range_val > 0 and (body / range_val) < 0.1
    
    def _is_bullish_engulfing(self, prev: dict, curr: dict) -> bool:
        prev_body = abs(prev['close'] - prev['open'])
        curr_body = abs(curr['close'] - curr['open'])
        return (prev['close'] < prev['open'] and 
                curr['close'] > curr['open'] and
                curr['open'] <= prev['close'] and
                curr['close'] >= prev['open'] and
                curr_body > prev_body)
    
    def _is_bearish_engulfing(self, prev: dict, curr: dict) -> bool:
        prev_body = abs(prev['close'] - prev['open'])
        curr_body = abs(curr['close'] - curr['open'])
        return (prev['close'] > prev['open'] and 
                curr['close'] < curr['open'] and
                curr['open'] >= prev['close'] and
                curr['close'] <= prev['open'] and
                curr_body > prev_body)
    
    def _is_hammer(self, candle: dict) -> bool:
        body = abs(candle['close'] - candle['open'])
        lower_shadow = min(candle['open'], candle['close']) - candle['low']
        upper_shadow = candle['high'] - max(candle['open'], candle['close'])
        return (lower_shadow > 2 * body and upper_shadow < 0.1 * lower_shadow and body > 0)

    def _is_shooting_star(self, candle: dict) -> bool:
        body = abs(candle['close'] - candle['open'])
        upper_shadow = candle['high'] - max(candle['open'], candle['close'])
        lower_shadow = min(candle['open'], candle['close']) - candle['low']
        return (upper_shadow > 2 * body and lower_shadow < 0.1 * upper_shadow and body > 0)

    def _is_morning_star(self, c1: dict, c2: dict, c3: dict) -> bool:
        return (c1['close'] < c1['open'] and # Bearish
                abs(c2['close'] - c2['open']) < abs(c1['close'] - c1['open']) * 0.3 and # Small body
                c3['close'] > c3['open'] and # Bullish
                c3['close'] > (c1['open'] + c1['close']) / 2) # Closes above midpoint of c1

    def _is_evening_star(self, c1: dict, c2: dict, c3: dict) -> bool:
        return (c1['close'] > c1['open'] and # Bullish
                abs(c2['close'] - c2['open']) < abs(c1['close'] - c1['open']) * 0.3 and # Small body
                c3['close'] < c3['open'] and # Bearish
                c3['close'] < (c1['open'] + c1['close']) / 2) # Closes below midpoint of c1

    def _is_tweezer_bottom(self, p: dict, c: dict) -> bool:
        return (abs(p['low'] - c['low']) < p['low'] * 0.0001 and p['close'] < p['open'] and c['close'] > c['open'])

    def _is_tweezer_top(self, p: dict, c: dict) -> bool:
        return (abs(p['high'] - c['high']) < p['high'] * 0.0001 and p['close'] > p['open'] and c['close'] < c['open'])
    
    def _detect_trend(self, candles: List[dict]) -> str:
        """Detect overall trend direction"""
        if len(candles) < 10:
            return 'neutral'
        
        closes = [c['close'] for c in candles[-10:]]
        ema = self._calculate_ema(closes, 5)
        
        if not ema:
            return 'neutral'
        
        if ema[-1] > ema[0] * 1.001:
            return 'uptrend'
        elif ema[-1] < ema[0] * 0.999:
            return 'downtrend'
        else:
            return 'neutral'
    
    def _calculate_momentum(self, candles: List[dict]) -> float:
        """Calculate price momentum"""
        if len(candles) < 5:
            return 0.0
        
        closes = [c['close'] for c in candles[-5:]]
        return (closes[-1] - closes[0]) / closes[0] * 100
    
    def _calculate_volatility(self, candles: List[dict]) -> float:
        """Calculate price volatility"""
        if len(candles) < 10:
            return 0.0
        
        closes = [c['close'] for c in candles[-10:]]
        return np.std(closes) / np.mean(closes) * 100
    
    def _analyze_volume(self, candles: List[dict]) -> dict:
        """Analyze volume patterns"""
        if len(candles) < 20:
            return {'avg': 0, 'trend': 'neutral'}
        
        volumes = [c.get('volume', 0) for c in candles[-20:]]
        avg_vol = sum(volumes) / 20
        
        recent_volumes = volumes[-5:]
        recent_avg = sum(recent_volumes) / 5
        
        if recent_avg > avg_vol * 1.2:
            trend = 'increasing'
        elif recent_avg < avg_vol * 0.8:
            trend = 'decreasing'
        else:
            trend = 'stable'
        
        return {'avg': avg_vol, 'trend': trend}
    
    def _find_support_resistance(self, candles: List[dict]) -> dict:
        """Find key support and resistance levels"""
        if len(candles) < 20:
            return {'support': 0, 'resistance': 0}
        
        lows = [c['low'] for c in candles[-20:]]
        highs = [c['high'] for c in candles[-20:]]
        
        return {
            'support': min(lows),
            'resistance': max(highs)
        }
    
    def _classify_market_regime(self, candles: List[dict]) -> str:
        """Classify market regime: trending, ranging, or volatile"""
        if len(candles) < 20:
            return 'unknown'
        
        closes = [c['close'] for c in candles[-20:]]
        volatility = np.std(closes) / np.mean(closes) * 100
        
        # Check for trend
        if closes[-1] > closes[0] * 1.002 or closes[-1] < closes[0] * 0.998:
            return 'trending'
        
        # Check for high volatility
        if volatility > 2.0:
            return 'volatile'
        
        return 'ranging'
    
    def _detect_patterns(self, candles: List[dict]) -> List[str]:
        """Detect candlestick patterns"""
        patterns = []
        
        if len(candles) < 3:
            return patterns
        
        # Three white soldiers
        if (candles[-1]['close'] > candles[-1]['open'] and
            candles[-2]['close'] > candles[-2]['open'] and
            candles[-3]['close'] > candles[-3]['open']):
            patterns.append('three_white_soldiers')
        
        # Three black crows
        if (candles[-1]['close'] < candles[-1]['open'] and
            candles[-2]['close'] < candles[-2]['open'] and
            candles[-3]['close'] < candles[-3]['open']):
            patterns.append('three_black_crows')
        
        return patterns
    
    def _rate_quality(self, confidence: float, scores: List[float]) -> str:
        """Rate signal quality"""
        avg_score = np.mean(scores)
        consistency = 1 - np.std(scores)
        
        combined = confidence * 0.5 + consistency * 0.3 + (avg_score if avg_score > 0.5 else 1-avg_score) * 0.2
        
        if combined > 0.85: return 'AAA+'
        elif combined > 0.8: return 'AAA'
        elif combined > 0.75: return 'AA+'
        elif combined > 0.7: return 'AA'
        elif combined > 0.65: return 'A+'
        elif combined > 0.6: return 'A'
        elif combined > 0.5: return 'B'
        else: return 'C'
    
    def _assess_risk(self, candles: List[dict], current: dict) -> str:
        """Assess trade risk level"""
        volatility = self._calculate_volatility(candles)
        
        if volatility > 3.0:
            return 'high'
        elif volatility > 1.5:
            return 'medium'
        else:
            return 'low'
    
    def _generate_reasons(self, rsi, macd, bollinger, volume, trend, pattern, direction: str) -> List[str]:
        """Generate human-readable reasons for the signal"""
        reasons = []
        
        if direction == 'CALL':
            if rsi > 0.7: reasons.append('RSI Oversold')
            if macd > 0.6: reasons.append('MACD Bullish Crossover')
            if bollinger > 0.7: reasons.append('Lower Bollinger Band Support')
            if trend > 0.7: reasons.append('Strong Uptrend')
            if pattern > 0.7: reasons.append('Bullish Candle Pattern')
        else:
            if rsi < 0.3: reasons.append('RSI Overbought')
            if macd < 0.4: reasons.append('MACD Bearish Crossover')
            if bollinger < 0.3: reasons.append('Upper Bollinger Band Resistance')
            if trend < 0.3: reasons.append('Strong Downtrend')
            if pattern < 0.3: reasons.append('Bearish Candle Pattern')
            
        return reasons if reasons else ['Multiple Technical Confluences']
    
    def update_performance(self, signal: dict, result: str):
        """Update performance tracking"""
        if result == 'win':
            self.performance_stats['correct_predictions'] += 1
            self.performance_stats['current_streak'] += 1
            self.performance_stats['win_streak'] = max(
                self.performance_stats['win_streak'],
                self.performance_stats['current_streak']
            )
        else:
            self.performance_stats['current_streak'] = 0
        
        total = self.performance_stats['total_signals']
        correct = self.performance_stats['correct_predictions']
        self.performance_stats['accuracy'] = correct / total if total > 0 else 0.0
    
    def get_stats(self) -> dict:
        """Get current performance statistics"""
        return self.performance_stats.copy()
