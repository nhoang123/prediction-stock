"""
Test script cho data processing module
Chạy file này để test data processing functionality
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.processing.data_processor import StockDataProcessor, validate_processed_data
from src.processing.feature_engineering import apply_advanced_features


def create_sample_data(symbols: list = ['VCB', 'VIC'], days: int = 60) -> pd.DataFrame:
    """Tạo sample data để test"""
    data = []
    start_date = datetime.now() - timedelta(days=days)
    
    for symbol in symbols:
        base_price = np.random.uniform(30000, 80000)  # Random base price
        
        for i in range(days):
            date = start_date + timedelta(days=i)
            
            # Simulate price movement
            price_change = np.random.normal(0, 0.02)  # 2% daily volatility
            if i == 0:
                close_price = base_price
            else:
                close_price = data[-1]['close_price'] * (1 + price_change) if data[-1]['symbol'] == symbol else base_price
            
            # Generate OHLC data
            open_price = close_price * np.random.uniform(0.98, 1.02)
            high_price = max(open_price, close_price) * np.random.uniform(1.0, 1.03)
            low_price = min(open_price, close_price) * np.random.uniform(0.97, 1.0)
            volume = np.random.randint(100000, 2000000)
            
            data.append({
                'symbol': symbol,
                'date': date,
                'open_price': round(open_price, 0),
                'high_price': round(high_price, 0),
                'low_price': round(low_price, 0),
                'close_price': round(close_price, 0),
                'volume': volume
            })
    
    return pd.DataFrame(data).sort_values(['symbol', 'date']).reset_index(drop=True)


def test_basic_processing():
    """Test basic data processing functionality"""
    print("🧪 Testing basic data processing...")
    
    # Create sample data
    df_sample = create_sample_data(['VCB', 'VIC'], days=30)
    print(f"📊 Created sample data: {len(df_sample)} records")
    
    # Initialize processor
    processor = StockDataProcessor()
    
    try:
        # Test data cleaning
        df_clean = processor.clean_raw_data(df_sample)
        print(f"✅ Data cleaning: {len(df_sample)} → {len(df_clean)} records")
        
        # Test feature creation
        df_features = processor.create_technical_features(df_clean)
        feature_cols = [col for col in df_features.columns if col not in df_sample.columns]
        print(f"✅ Technical features: Created {len(feature_cols)} features")
        
        # Test complete processing
        df_processed, stats = processor.process_complete(df_sample)
        print(f"✅ Complete processing: {stats.input_records} → {stats.output_records} records")
        print(f"📈 Features created: {len(stats.features_created)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in basic processing: {e}")
        return False


def test_feature_engineering():
    """Test advanced feature engineering"""
    print("\n🧪 Testing advanced feature engineering...")
    
    # Create sample data with more records for better features
    df_sample = create_sample_data(['TEST'], days=100)
    
    try:
        # Apply advanced features
        df_advanced = apply_advanced_features(df_sample)
        
        advanced_features = [col for col in df_advanced.columns if col not in df_sample.columns]
        print(f"✅ Advanced features: Created {len(advanced_features)} features")
        
        # Show sample features
        sample_features = advanced_features[:8]
        print(f"📊 Sample features: {', '.join(sample_features)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in feature engineering: {e}")
        return False


def test_data_validation():
    """Test data validation functionality"""
    print("\n🧪 Testing data validation...")
    
    # Create processed sample data
    processor = StockDataProcessor()
    df_sample = create_sample_data(['VCB', 'VIC'], days=50)
    df_processed, _ = processor.process_complete(df_sample)
    
    try:
        # Validate processed data
        validation = validate_processed_data(df_processed)
        
        print(f"✅ Validation status: {validation['status']}")
        print(f"📊 Total records: {validation['total_records']}")
        print(f"📈 Total symbols: {validation['total_symbols']}")
        print(f"📅 Date range: {validation['date_range']['start']} to {validation['date_range']['end']}")
        
        # Check missing data
        missing_data = validation.get('missing_data', {})
        if missing_data:
            print("⚠️ Missing data check:")
            for col, info in list(missing_data.items())[:3]:
                print(f"  {col}: {info['count']} missing ({info['percentage']}%)")
        
        return validation['status'] == 'success'
        
    except Exception as e:
        print(f"❌ Error in validation: {e}")
        return False


def test_performance():
    """Test processing performance với larger dataset"""
    print("\n🧪 Testing processing performance...")
    
    try:
        # Create larger dataset
        df_large = create_sample_data(['VCB', 'VIC', 'VHM', 'BID', 'CTG'], days=200)
        print(f"📊 Large dataset: {len(df_large)} records, {df_large['symbol'].nunique()} symbols")
        
        # Time the processing
        import time
        start_time = time.time()
        
        processor = StockDataProcessor()
        df_processed, stats = processor.process_complete(df_large)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        print(f"⏱️ Processing time: {processing_time:.2f} seconds")
        print(f"🚀 Speed: {len(df_processed) / processing_time:.0f} records/second")
        print(f"✅ Output: {stats.output_records} records with {len(stats.features_created)} features")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in performance test: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 DATA PROCESSING MODULE TESTING")
    print("=" * 60)
    
    # Run all tests
    tests = [
        ("Basic Processing", test_basic_processing),
        ("Feature Engineering", test_feature_engineering), 
        ("Data Validation", test_data_validation),
        ("Performance", test_performance)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        results[test_name] = test_func()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:20}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Data processing module is ready to use.")
    else:
        print(f"\n⚠️ {total - passed} test(s) failed. Please check the errors above.")