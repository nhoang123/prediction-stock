"""
Feature Engineering utilities và advanced technical indicators
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class AdvancedFeatureEngineer:
    """
    Class cho advanced feature engineering
    """
    
    @staticmethod
    def calculate_bollinger_bands(prices: pd.Series, window: int = 20, std_dev: float = 2) -> Dict[str, pd.Series]:
        """
        Tính Bollinger Bands
        Args:
            prices: Series giá close
            window: Cửa sổ tính MA
            std_dev: Số standard deviations
        Returns:
            Dict chứa upper, lower, middle bands
        """
        sma = prices.rolling(window=window).mean()
        std = prices.rolling(window=window).std()
        
        return {
            'bb_upper': sma + (std * std_dev),
            'bb_lower': sma - (std * std_dev),
            'bb_middle': sma,
            'bb_width': (sma + std * std_dev) - (sma - std * std_dev),
            'bb_position': (prices - sma) / (std * std_dev)  # Position within bands
        }
    
    @staticmethod
    def calculate_macd(prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """
        Tính MACD indicator
        Args:
            prices: Series giá close
            fast: Fast EMA window
            slow: Slow EMA window  
            signal: Signal line EMA window
        Returns:
            Dict chứa MACD line, signal line, histogram
        """
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal).mean()
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line,
            'macd_signal': signal_line,
            'macd_histogram': histogram
        }
    
    @staticmethod
    def calculate_stochastic(high: pd.Series, low: pd.Series, close: pd.Series, 
                           k_window: int = 14, d_window: int = 3) -> Dict[str, pd.Series]:
        """
        Tính Stochastic Oscillator
        Args:
            high, low, close: Price series
            k_window: %K window
            d_window: %D smoothing window
        Returns:
            Dict chứa %K và %D
        """
        lowest_low = low.rolling(window=k_window).min()
        highest_high = high.rolling(window=k_window).max()
        
        k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=d_window).mean()
        
        return {
            'stoch_k': k_percent,
            'stoch_d': d_percent
        }
    
    @staticmethod
    def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
        """
        Tính Average True Range (ATR)
        Args:
            high, low, close: Price series
            window: ATR window
        Returns:
            ATR series
        """
        # True Range components
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        # True Range = max of the three
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # ATR = EMA of True Range
        atr = true_range.ewm(span=window).mean()
        
        return atr
    
    @staticmethod
    def calculate_support_resistance_levels(prices: pd.Series, window: int = 20) -> Dict[str, pd.Series]:
        """
        Tính dynamic support/resistance levels
        Args:
            prices: Series giá close
            window: Window để tính levels
        Returns:
            Dict chứa support/resistance levels
        """
        # Rolling min/max
        support = prices.rolling(window=window).min()
        resistance = prices.rolling(window=window).max()
        
        # Pivot points (simplified)
        pivot = (prices.rolling(window=3).max() + prices.rolling(window=3).min() + prices) / 3
        
        return {
            'support_level': support,
            'resistance_level': resistance,
            'pivot_point': pivot,
            'distance_to_support': (prices - support) / support * 100,
            'distance_to_resistance': (resistance - prices) / prices * 100
        }
    
    @staticmethod
    def calculate_volume_indicators(volume: pd.Series, prices: pd.Series) -> Dict[str, pd.Series]:
        """
        Tính volume-based indicators
        Args:
            volume: Volume series
            prices: Price series
        Returns:
            Dict chứa volume indicators
        """
        # Volume moving averages
        vol_ma_10 = volume.rolling(window=10).mean()
        vol_ma_30 = volume.rolling(window=30).mean()
        
        # Volume Rate of Change
        vol_roc = volume.pct_change(periods=5) * 100
        
        # On Balance Volume (OBV)
        price_change = prices.diff()
        obv = (volume * np.sign(price_change)).cumsum()
        
        # Volume Price Trend (VPT)
        vpt = (volume * prices.pct_change()).cumsum()
        
        return {
            'volume_ma_10': vol_ma_10,
            'volume_ma_30': vol_ma_30,
            'volume_ratio': volume / vol_ma_10,
            'volume_roc': vol_roc,
            'obv': obv,
            'vpt': vpt,
            'volume_surge': (volume > vol_ma_10 * 1.5).astype(int)  # Volume surge flag
        }
    
    @staticmethod
    def create_lag_features(df: pd.DataFrame, columns: List[str], lags: List[int]) -> pd.DataFrame:
        """
        Tạo lag features cho time series
        Args:
            df: DataFrame
            columns: Columns cần tạo lag
            lags: List số ngày lag
        Returns:
            DataFrame với lag features
        """
        df_lagged = df.copy()
        
        for col in columns:
            if col in df.columns:
                for lag in lags:
                    df_lagged[f'{col}_lag_{lag}'] = df[col].shift(lag)
        
        return df_lagged
    
    @staticmethod
    def create_rolling_features(df: pd.DataFrame, columns: List[str], windows: List[int]) -> pd.DataFrame:
        """
        Tạo rolling statistical features
        Args:
            df: DataFrame
            columns: Columns cần tạo rolling features
            windows: List window sizes
        Returns:
            DataFrame với rolling features
        """
        df_rolling = df.copy()
        
        for col in columns:
            if col in df.columns:
                for window in windows:
                    df_rolling[f'{col}_roll_mean_{window}'] = df[col].rolling(window=window).mean()
                    df_rolling[f'{col}_roll_std_{window}'] = df[col].rolling(window=window).std()
                    df_rolling[f'{col}_roll_min_{window}'] = df[col].rolling(window=window).min()
                    df_rolling[f'{col}_roll_max_{window}'] = df[col].rolling(window=window).max()
        
        return df_rolling
    


class MarketRegimeDetector:
    """
    Class để detect market regimes (bull/bear/sideways)
    """
    
    @staticmethod
    def detect_trend_regime(prices: pd.Series, short_window: int = 10, long_window: int = 50) -> pd.Series:
        """
        Detect trend regime based on moving averages
        Args:
            prices: Price series
            short_window: Short MA window
            long_window: Long MA window
        Returns:
            Series với regime labels (1=Bull, 0=Sideways, -1=Bear)
        """
        ma_short = prices.rolling(window=short_window).mean()
        ma_long = prices.rolling(window=long_window).mean()
        
        # Simple regime classification
        regime = pd.Series(index=prices.index, dtype=int)
        regime[ma_short > ma_long * 1.02] = 1   # Bull market
        regime[ma_short < ma_long * 0.98] = -1  # Bear market
        regime[(ma_short >= ma_long * 0.98) & (ma_short <= ma_long * 1.02)] = 0  # Sideways
        
        # Forward fill missing values
        regime = regime.ffill().fillna(0)
        
        return regime
    
    @staticmethod
    def detect_volatility_regime(returns: pd.Series, window: int = 30, threshold: float = 1.5) -> pd.Series:
        """
        Detect volatility regime
        Args:
            returns: Return series
            window: Rolling window
            threshold: Threshold multiplier for high volatility
        Returns:
            Series với volatility regime (1=High, 0=Normal)
        """
        volatility = returns.rolling(window=window).std()
        vol_mean = volatility.rolling(window=window*2).mean()
        
        high_vol_regime = (volatility > vol_mean * threshold).astype(int)
        
        return high_vol_regime


def apply_advanced_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply tất cả advanced features cho DataFrame
    Args:
        df: DataFrame với basic features
    Returns:
        DataFrame với advanced features
    """
    logger.info("🔧 Applying advanced feature engineering...")
    
    df_advanced = df.copy()
    engineer = AdvancedFeatureEngineer()
    detector = MarketRegimeDetector()
    
    # Process each symbol separately
    for symbol in df_advanced['symbol'].unique():
        mask = df_advanced['symbol'] == symbol
        symbol_data = df_advanced[mask].sort_values('date')
        
        if len(symbol_data) < 50:  # Skip symbols with insufficient data
            continue
        
        logger.info(f"📊 Adding advanced features for {symbol}")
        
        # Price series
        prices = symbol_data['close_price']
        high_prices = symbol_data['high_price']
        low_prices = symbol_data['low_price']
        volumes = symbol_data['volume'] if 'volume' in symbol_data.columns else None
        
        # Bollinger Bands
        bb_features = engineer.calculate_bollinger_bands(prices)
        for name, series in bb_features.items():
            df_advanced.loc[mask, name] = series.values
        
        # MACD
        macd_features = engineer.calculate_macd(prices)
        for name, series in macd_features.items():
            df_advanced.loc[mask, name] = series.values
        
        # Stochastic
        stoch_features = engineer.calculate_stochastic(high_prices, low_prices, prices)
        for name, series in stoch_features.items():
            df_advanced.loc[mask, name] = series.values
        
        # ATR
        atr = engineer.calculate_atr(high_prices, low_prices, prices)
        df_advanced.loc[mask, 'atr'] = atr.values
        
        # Support/Resistance
        sr_features = engineer.calculate_support_resistance_levels(prices)
        for name, series in sr_features.items():
            df_advanced.loc[mask, name] = series.values
        
        # Volume indicators (if volume data available)
        if volumes is not None and not volumes.isna().all():
            vol_features = engineer.calculate_volume_indicators(volumes, prices)
            for name, series in vol_features.items():
                df_advanced.loc[mask, name] = series.values
        
        # Market regime detection
        if 'daily_return' in symbol_data.columns:
            returns = symbol_data['daily_return'] / 100  # Convert to decimal
            trend_regime = detector.detect_trend_regime(prices)
            vol_regime = detector.detect_volatility_regime(returns)
            
            df_advanced.loc[mask, 'trend_regime'] = trend_regime.values
            df_advanced.loc[mask, 'volatility_regime'] = vol_regime.values
    
    logger.info("✅ Advanced features applied successfully")
    
    return df_advanced


if __name__ == "__main__":
    # Test advanced features
    print("🧪 Testing advanced feature engineering...")
    
    # Create sample data
    dates = pd.date_range('2024-01-01', periods=100)
    sample_data = pd.DataFrame({
        'symbol': ['TEST'] * 100,
        'date': dates,
        'close_price': 50000 + np.cumsum(np.random.randn(100) * 1000),
        'high_price': lambda x: x['close_price'] + np.random.rand(100) * 1000,
        'low_price': lambda x: x['close_price'] - np.random.rand(100) * 1000,
        'volume': np.random.randint(100000, 1000000, 100)
    })
    
    # Apply advanced features
    df_with_features = apply_advanced_features(sample_data)
    
    new_features = [col for col in df_with_features.columns if col not in sample_data.columns]
    print(f"✅ Created {len(new_features)} advanced features")
    print(f"📊 Sample features: {new_features[:10]}")
    
    print("🎉 Advanced feature engineering test completed!")