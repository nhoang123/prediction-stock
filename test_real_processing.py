"""
Test processing với dữ liệu thực từ database
"""
import sys
import os
import pandas as pd
from sqlalchemy import create_engine

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from src.processing.data_processor import StockDataProcessor
from src.processing.feature_engineering import apply_advanced_features


def test_real_data_processing():
    """Test processing với dữ liệu thực từ database"""
    
    print("=" * 60)
    print("🚀 PROCESSING REAL DATA FROM DATABASE")
    print("=" * 60)
    
    # 1. Load data from database
    db_path = os.path.join('data', 'stock_data.db')
    db_url = f'sqlite:///{os.path.abspath(db_path)}'
    engine = create_engine(db_url, echo=False)
    
    print("\n📊 Loading data from database...")
    df_raw = pd.read_sql("SELECT * FROM stock_raw", engine)
    print(f"✅ Loaded {len(df_raw)} records from database")
    print(f"📈 Symbols: {df_raw['symbol'].nunique()}")
    print(f"📅 Date range: {df_raw['date'].min()} to {df_raw['date'].max()}")
    
    # 2. Process data
    print("\n🔧 Processing data...")
    processor = StockDataProcessor()
    
    try:
        df_processed, stats = processor.process_complete(df_raw)
        
        print(f"\n✅ Processing completed successfully!")
        print(f"📊 Statistics:")
        print(f"   - Input records: {stats.input_records}")
        print(f"   - Output records: {stats.output_records}")
        print(f"   - Removed duplicates: {stats.removed_duplicates}")
        print(f"   - Removed nulls: {stats.removed_nulls}")
        print(f"   - Symbols processed: {stats.symbols_processed}")
        print(f"   - Features created: {len(stats.features_created)}")
        
        # 3. Show features
        print(f"\n📈 Created Features:")
        new_features = [f for f in stats.features_created if f not in df_raw.columns]
        for i, feature in enumerate(new_features, 1):
            print(f"   {i:2d}. {feature}")
        
        # 4. Show sample processed data
        print(f"\n📊 Sample Processed Data (first 5 rows):")
        display_cols = ['symbol', 'date', 'close_price', 'sma_5', 'sma_20', 'rsi', 'price_change_pct']
        available_cols = [col for col in display_cols if col in df_processed.columns]
        print(df_processed[available_cols].head())
        
        # 5. Save to stock_clean table
        print(f"\n💾 Saving processed data to database...")
        df_processed.to_sql('stock_clean', engine, if_exists='replace', index=False)
        
        # Verify saved data
        result = pd.read_sql("SELECT COUNT(*) as count FROM stock_clean", engine)
        saved_count = result['count'][0]
        print(f"✅ Saved {saved_count} records to stock_clean table")
        
        # 6. Apply advanced features (optional)
        print(f"\n🔧 Applying advanced features...")
        df_advanced = apply_advanced_features(df_processed)
        
        advanced_features = [col for col in df_advanced.columns if col not in df_processed.columns]
        print(f"✅ Added {len(advanced_features)} advanced features")
        print(f"📈 Advanced features: {', '.join(advanced_features[:8])}...")
        
        # Save advanced features
        df_advanced.to_sql('stock_clean', engine, if_exists='replace', index=False)
        print(f"💾 Updated stock_clean with advanced features")
        
        print("\n" + "=" * 60)
        print("🎉 REAL DATA PROCESSING COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error during processing: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_real_data_processing()
    
    if success:
        print("\n✅ You can now use the processed data from 'stock_clean' table!")
        print("   - Basic features: SMA, EMA, RSI, etc.")
        print("   - Advanced features: Bollinger Bands, MACD, Stochastic, etc.")
        print("   - Time features: day_of_week, month, quarter, etc.")
        print("   - Market features: relative_volume, price_position, etc.")
    else:
        print("\n❌ Processing failed. Please check the errors above.")
