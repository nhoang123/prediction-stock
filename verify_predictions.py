"""
Verify prediction data trong database
"""
from sqlalchemy import create_engine, text
import pandas as pd
import os

# Database path
db_path = os.path.join('data', 'stock_data.db')
db_url = f'sqlite:///{os.path.abspath(db_path)}'
engine = create_engine(db_url, echo=False)

print("=" * 70)
print("🔍 VERIFYING PREDICTION DATA")
print("=" * 70)

# Check stock_predictions table
with engine.connect() as conn:
    # Get table info
    result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
    tables = [row[0] for row in result]
    print(f"\n📋 Available tables: {', '.join(tables)}")
    
    # Check predictions table
    if 'stock_predictions' in tables:
        # Count records
        result = conn.execute(text("SELECT COUNT(*) FROM stock_predictions"))
        count = result.scalar()
        print(f"\n📊 Total predictions: {count}")
        
        # Get columns
        result = conn.execute(text("PRAGMA table_info(stock_predictions)"))
        columns = [row[1] for row in result]
        print(f"📋 Columns: {', '.join(columns)}")
        
        # Sample data
        print(f"\n📈 Sample predictions (all records):")
        df = pd.read_sql("SELECT * FROM stock_predictions ORDER BY price_change_percent DESC", engine)
        
        # Display key columns
        display_df = df[['symbol', 'current_price', 'predicted_price', 'price_change_percent', 'confidence_score']].copy()
        display_df['current_price'] = display_df['current_price'].apply(lambda x: f"{x:,.0f}")
        display_df['predicted_price'] = display_df['predicted_price'].apply(lambda x: f"{x:,.0f}")
        display_df['price_change_percent'] = display_df['price_change_percent'].apply(lambda x: f"{x:+.2f}%")
        display_df['confidence_score'] = display_df['confidence_score'].apply(lambda x: f"{x:.2f}")
        
        print(display_df.to_string(index=False))
        
        # Statistics
        print(f"\n📊 Statistics:")
        print(f"   Avg predicted change: {df['price_change_percent'].mean():+.2f}%")
        print(f"   Max predicted change: {df['price_change_percent'].max():+.2f}%")
        print(f"   Min predicted change: {df['price_change_percent'].min():+.2f}%")
        print(f"   Avg confidence: {df['confidence_score'].mean():.2f}")
        
        # Distribution
        print(f"\n📈 Prediction Distribution:")
        bullish = len(df[df['price_change_percent'] > 2])
        bearish = len(df[df['price_change_percent'] < -2])
        neutral = len(df) - bullish - bearish
        print(f"   🟢 Bullish (>2%): {bullish} stocks ({bullish/len(df)*100:.1f}%)")
        print(f"   🔴 Bearish (<-2%): {bearish} stocks ({bearish/len(df)*100:.1f}%)")
        print(f"   ⚪ Neutral: {neutral} stocks ({neutral/len(df)*100:.1f}%)")
        
    else:
        print("❌ Table 'stock_predictions' not found!")

# Compare all 3 tables
print(f"\n" + "=" * 70)
print("📊 DATABASE SUMMARY")
print("=" * 70)

with engine.connect() as conn:
    for table in ['stock_raw', 'stock_clean', 'stock_predictions']:
        if table in tables:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
            count = result.scalar()
            
            result = conn.execute(text(f"PRAGMA table_info({table})"))
            col_count = len([row for row in result])
            
            print(f"✅ {table:20s}: {count:3d} records, {col_count:2d} columns")

print("\n" + "=" * 70)
print("✅ VERIFICATION COMPLETED!")
print("=" * 70)
