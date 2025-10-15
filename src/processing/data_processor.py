"""
Data Processing và Feature Engineering cho dữ liệu chứng khoán
Xử lý dữ liệu từ stock_raw → tạo features → lưu vào stock_clean
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import logging
from dataclasses import dataclass

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ProcessingStats:
    """Dataclass để track statistics của quá trình processing"""
    input_records: int
    output_records: int
    removed_duplicates: int
    removed_nulls: int
    symbols_processed: int
    features_created: List[str]


class StockDataProcessor:
    """
    Class chính để xử lý và tạo features cho dữ liệu chứng khoán
    """
    
    def __init__(self):
        self.stats = None
    
    def clean_raw_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Làm sạch dữ liệu thô từ crawling
        Args:
            df: DataFrame từ stock_raw table
        Returns:
            DataFrame đã được làm sạch
        """
        logger.info(f"🧹 Starting data cleaning for {len(df)} records")
        
        if df.empty:
            logger.warning("⚠️ Input DataFrame is empty")
            return df
        
        original_count = len(df)
        
        # 1. Remove duplicates based on symbol + date(Xóa các bản sao dựa trên ký hiệu + ngày)
        df_clean = df.drop_duplicates(subset=['symbol', 'date'], keep='last')
        duplicates_removed = original_count - len(df_clean)
        logger.info(f"🔄 Removed {duplicates_removed} duplicate records")
        
        # 2. Remove records with null critical prices
        critical_columns = ['close_price', 'date', 'symbol']
        before_null_removal = len(df_clean)
        df_clean = df_clean.dropna(subset=critical_columns)
        nulls_removed = before_null_removal - len(df_clean)
        logger.info(f"❌ Removed {nulls_removed} records with null critical data")
        
        # 3. Data type conversions
        df_clean['date'] = pd.to_datetime(df_clean['date'])
        df_clean['symbol'] = df_clean['symbol'].str.upper().str.strip()
        
        # 4. Price validation (remove negative prices, outliers)
        price_columns = ['open_price', 'high_price', 'low_price', 'close_price']
        for col in price_columns:
            if col in df_clean.columns:
                # Remove negative prices
                df_clean = df_clean[df_clean[col] >= 0]
                
                # Remove extreme outliers (prices > 10x median)
                median_price = df_clean[col].median()
                if median_price > 0:
                    df_clean = df_clean[df_clean[col] <= median_price * 10]
        
        # 5. Volume validation
        if 'volume' in df_clean.columns:
            df_clean = df_clean[df_clean['volume'] >= 0]
        
        # 6. Sort by symbol and date
        df_clean = df_clean.sort_values(['symbol', 'date']).reset_index(drop=True)
        
        logger.info(f"✅ Data cleaning complete: {len(df_clean)} clean records")
        
        return df_clean
    
    def create_technical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Tạo các technical indicators và features
        Args:
            df: DataFrame đã clean
        Returns:
            DataFrame với features mới
        """
        logger.info("🔧 Creating technical features...")
        
        if df.empty:
            return df
        
        df_features = df.copy()
        
        # Process each symbol separately
        for symbol in df_features['symbol'].unique():
            mask = df_features['symbol'] == symbol
            symbol_data = df_features[mask].sort_values('date')
            
            logger.info(f"📊 Processing features for {symbol} ({len(symbol_data)} records)")
            
            # 1. Daily Returns (% change)
            df_features.loc[mask, 'daily_return'] = symbol_data['close_price'].pct_change() * 100
            
            # 2. Moving Averages
            df_features.loc[mask, 'ma_5'] = symbol_data['close_price'].rolling(window=5, min_periods=1).mean()
            df_features.loc[mask, 'ma_20'] = symbol_data['close_price'].rolling(window=20, min_periods=1).mean()
            df_features.loc[mask, 'ma_50'] = symbol_data['close_price'].rolling(window=50, min_periods=1).mean()
            
            # 3. Volatility (rolling standard deviation of returns)
            returns = symbol_data['close_price'].pct_change()
            df_features.loc[mask, 'volatility'] = returns.rolling(window=20, min_periods=1).std() * 100
            
            # 4. Price momentum indicators
            df_features.loc[mask, 'price_momentum_5'] = (
                symbol_data['close_price'] / symbol_data['close_price'].shift(5) - 1
            ) * 100
            
            df_features.loc[mask, 'price_momentum_20'] = (
                symbol_data['close_price'] / symbol_data['close_price'].shift(20) - 1
            ) * 100
            
            # 5. High-Low spread
            df_features.loc[mask, 'hl_spread'] = (
                (symbol_data['high_price'] - symbol_data['low_price']) / symbol_data['close_price'] * 100
            )
            
            # 6. Volume momentum
            if 'volume' in symbol_data.columns:
                df_features.loc[mask, 'volume_ma_10'] = symbol_data['volume'].rolling(window=10, min_periods=1).mean()
                df_features.loc[mask, 'volume_ratio'] = symbol_data['volume'] / df_features.loc[mask, 'volume_ma_10']
            
            # 7. Support and Resistance levels (simplified)
            df_features.loc[mask, 'support_20'] = symbol_data['low_price'].rolling(window=20, min_periods=1).min()
            df_features.loc[mask, 'resistance_20'] = symbol_data['high_price'].rolling(window=20, min_periods=1).max()
            
            # 8. RSI (Relative Strength Index) - simplified version
            delta = symbol_data['close_price'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14, min_periods=1).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14, min_periods=1).mean()
            rs = gain / loss
            df_features.loc[mask, 'rsi'] = 100 - (100 / (1 + rs))
        
        # Fill remaining NaN values with forward fill then backward fill
        numeric_columns = df_features.select_dtypes(include=[np.number]).columns
        df_features[numeric_columns] = df_features.groupby('symbol')[numeric_columns].ffill().bfill()
        
        logger.info("✅ Technical features created successfully")
        
        return df_features
    
    def create_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Tạo time-based features từ date column
        Args:
            df: DataFrame với date column
        Returns:
            DataFrame với time features
        """
        logger.info("📅 Creating time-based features...")
        
        if df.empty or 'date' not in df.columns:
            return df
        
        df_time = df.copy()
        
        # Extract time components
        df_time['year'] = df_time['date'].dt.year
        df_time['month'] = df_time['date'].dt.month
        df_time['day_of_week'] = df_time['date'].dt.dayofweek  # 0=Monday, 6=Sunday
        df_time['day_of_month'] = df_time['date'].dt.day
        df_time['quarter'] = df_time['date'].dt.quarter
        
        # Create cyclical features (better for ML models)
        df_time['month_sin'] = np.sin(2 * np.pi * df_time['month'] / 12)
        df_time['month_cos'] = np.cos(2 * np.pi * df_time['month'] / 12)
        df_time['day_sin'] = np.sin(2 * np.pi * df_time['day_of_week'] / 7)
        df_time['day_cos'] = np.cos(2 * np.pi * df_time['day_of_week'] / 7)
        
        # Market session indicators
        df_time['is_month_end'] = df_time['date'].dt.is_month_end.astype(int)
        df_time['is_quarter_end'] = df_time['date'].dt.is_quarter_end.astype(int)
        
        logger.info("✅ Time features created successfully")
        
        return df_time
    
    def create_market_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Tạo market-wide features (so sánh với thị trường chung)
        Args:
            df: DataFrame với dữ liệu multi-symbol
        Returns:
            DataFrame với market features
        """
        logger.info("🏛️ Creating market-wide features...")
        
        if df.empty:
            return df
        
        df_market = df.copy()
        
        # Calculate daily market average (across all symbols)
        daily_market_data = df_market.groupby('date').agg({
            'close_price': 'mean',
            'volume': 'sum',
            'daily_return': 'mean'
        }).rename(columns={
            'close_price': 'market_avg_price',
            'volume': 'market_total_volume',
            'daily_return': 'market_avg_return'
        })
        
        # Merge back to main dataframe
        df_market = df_market.merge(daily_market_data, on='date', how='left')
        
        # Create relative performance features
        df_market['relative_performance'] = df_market['daily_return'] - df_market['market_avg_return']
        df_market['price_vs_market'] = df_market['close_price'] / df_market['market_avg_price']
        
        # Volume relative to market
        if 'volume' in df_market.columns:
            df_market['volume_vs_market'] = df_market['volume'] / df_market['market_total_volume'] * 100
        
        logger.info("✅ Market features created successfully")
        
        return df_market
    
    def process_complete(self, df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, ProcessingStats]:
        """
        Complete processing pipeline
        Args:
            df_raw: Raw DataFrame từ database
        Returns:
            Tuple của (processed DataFrame, ProcessingStats)
        """
        logger.info("🚀 Starting complete data processing pipeline...")
        
        input_count = len(df_raw)
        input_symbols = df_raw['symbol'].nunique() if not df_raw.empty else 0
        
        # Step 1: Clean data
        df_clean = self.clean_raw_data(df_raw)
        
        # Step 2: Create technical features
        df_features = self.create_technical_features(df_clean)
        
        # Step 3: Create time features
        df_time = self.create_time_features(df_features)
        
        # Step 4: Create market features
        df_final = self.create_market_features(df_time)
        
        # Calculate stats
        features_created = [
            'daily_return', 'ma_5', 'ma_20', 'ma_50', 'volatility',
            'price_momentum_5', 'price_momentum_20', 'hl_spread',
            'volume_ma_10', 'volume_ratio', 'support_20', 'resistance_20', 'rsi',
            'year', 'month', 'day_of_week', 'quarter',
            'month_sin', 'month_cos', 'day_sin', 'day_cos',
            'is_month_end', 'is_quarter_end',
            'market_avg_price', 'market_total_volume', 'market_avg_return',
            'relative_performance', 'price_vs_market', 'volume_vs_market'
        ]
        
        self.stats = ProcessingStats(
            input_records=input_count,
            output_records=len(df_final),
            removed_duplicates=input_count - len(df_clean),
            removed_nulls=0,  # Calculated during cleaning
            symbols_processed=input_symbols,
            features_created=features_created
        )
        
        logger.info(f"✅ Processing complete: {len(df_final)} records with {len(features_created)} features")
        
        return df_final, self.stats


def validate_processed_data(df: pd.DataFrame) -> Dict[str, any]:
    """
    Validate processed data quality
    Args:
        df: Processed DataFrame
    Returns:
        Dictionary với validation results
    """
    if df.empty:
        return {'status': 'error', 'message': 'DataFrame is empty'}
    
    validation_results = {
        'status': 'success',
        'total_records': len(df),
        'total_symbols': df['symbol'].nunique(),
        'date_range': {
            'start': df['date'].min().date(),
            'end': df['date'].max().date()
        },
        'missing_data': {},
        'data_quality': {}
    }
    
    # Check for missing data in critical columns
    critical_columns = ['symbol', 'date', 'close_price', 'daily_return', 'ma_5', 'ma_20']
    for col in critical_columns:
        if col in df.columns:
            missing_count = df[col].isnull().sum()
            missing_pct = (missing_count / len(df)) * 100
            validation_results['missing_data'][col] = {
                'count': missing_count,
                'percentage': round(missing_pct, 2)
            }
    
    # Data quality metrics
    validation_results['data_quality'] = {
        'avg_daily_return': round(df['daily_return'].mean(), 2) if 'daily_return' in df.columns else None,
        'avg_volatility': round(df['volatility'].mean(), 2) if 'volatility' in df.columns else None,
        'price_range': {
            'min': round(df['close_price'].min(), 0),
            'max': round(df['close_price'].max(), 0)
        } if 'close_price' in df.columns else None
    }
    
    return validation_results


if __name__ == "__main__":
    # Test processing với sample data
    print("🧪 Testing data processing...")
    
    # Create sample data
    sample_data = {
        'symbol': ['VCB'] * 30 + ['VIC'] * 30,
        'date': pd.date_range('2024-01-01', periods=30).tolist() * 2,
        'close_price': np.random.normal(50000, 5000, 60),
        'open_price': np.random.normal(50000, 5000, 60),
        'high_price': np.random.normal(52000, 5000, 60),
        'low_price': np.random.normal(48000, 5000, 60),
        'volume': np.random.randint(100000, 1000000, 60)
    }
    
    df_sample = pd.DataFrame(sample_data)
    
    # Process data
    processor = StockDataProcessor()
    df_processed, stats = processor.process_complete(df_sample)
    
    print(f"✅ Processed {stats.input_records} → {stats.output_records} records")
    print(f"📊 Created {len(stats.features_created)} features")
    print(f"🏛️ Processed {stats.symbols_processed} symbols")
    
    # Validate results
    validation = validate_processed_data(df_processed)
    print(f"✅ Validation: {validation['status']}")
    print(f"📈 Data quality: {validation['data_quality']}")