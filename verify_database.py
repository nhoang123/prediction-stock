"""
Script để verify dữ liệu trong database
"""
from sqlalchemy import create_engine, text
import pandas as pd
import os

# Database path
db_path = os.path.join('data', 'stock_data.db')
db_url = f'sqlite:///{os.path.abspath(db_path)}'

# Create engine
engine = create_engine(db_url, echo=False)

print("🔍 Checking database...")
print("=" * 60)

# Query database
with engine.connect() as conn:
    # Get table names
    result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
    tables = [row[0] for row in result]
    print(f"📋 Available tables: {', '.join(tables)}")
    print()
    
    # Check stock_raw table
    if 'stock_raw' in tables:
        # Count records
        result = conn.execute(text("SELECT COUNT(*) FROM stock_raw"))
        count = result.scalar()
        print(f"📊 Total records in stock_raw: {count}")
        
        # Get date range
        result = conn.execute(text("SELECT MIN(date), MAX(date) FROM stock_raw"))
        min_date, max_date = result.fetchone()
        print(f"📅 Date range: {min_date} to {max_date}")
        
        # Get unique symbols
        result = conn.execute(text("SELECT COUNT(DISTINCT symbol) FROM stock_raw"))
        unique_stocks = result.scalar()
        print(f"🏢 Unique stocks: {unique_stocks}")
        
        # Show sample data
        print(f"\n📈 Sample data (first 10 rows):")
        df = pd.read_sql("SELECT * FROM stock_raw LIMIT 10", conn)
        print(df)
        
        # Records per symbol
        print(f"\n📊 Records per stock:")
        df_counts = pd.read_sql("SELECT symbol, COUNT(*) as count FROM stock_raw GROUP BY symbol ORDER BY count DESC", conn)
        for _, row in df_counts.iterrows():
            print(f"   {row['symbol']}: {row['count']} records")
    else:
        print("❌ Table 'stock_raw' not found!")

print("\n" + "=" * 60)
print("✅ Database verification completed!")
