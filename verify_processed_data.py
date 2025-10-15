"""
Verify processed data trong database
"""
from sqlalchemy import create_engine
import pandas as pd
import os

# Database path
db_path = os.path.join('data', 'stock_data.db')
db_url = f'sqlite:///{os.path.abspath(db_path)}'
engine = create_engine(db_url, echo=False)

print("=" * 60)
print("🔍 VERIFYING PROCESSED DATA")
print("=" * 60)

# Check stock_clean table
print("\n📊 Checking stock_clean table...")
df_clean = pd.read_sql("SELECT * FROM stock_clean LIMIT 10", engine)

print(f"✅ Total records: {len(pd.read_sql('SELECT * FROM stock_clean', engine))}")
print(f"📈 Total columns: {len(df_clean.columns)}")

print(f"\n📋 Available columns:")
for i, col in enumerate(df_clean.columns, 1):
    print(f"   {i:2d}. {col}")

print(f"\n📊 Sample data (first 5 rows):")
display_cols = ['symbol', 'date', 'close_price', 'rsi', 'daily_return', 'volatility']
available_cols = [col for col in display_cols if col in df_clean.columns]
df_sample = pd.read_sql(f"SELECT {', '.join(available_cols)} FROM stock_clean LIMIT 5", engine)
print(df_sample)

# Statistics
print(f"\n📈 Data Statistics:")
df_all = pd.read_sql("SELECT * FROM stock_clean", engine)
print(f"   - Total records: {len(df_all)}")
print(f"   - Unique symbols: {df_all['symbol'].nunique()}")
print(f"   - Date range: {df_all['date'].min()} to {df_all['date'].max()}")

# Check for missing values in key columns
print(f"\n🔍 Missing values check:")
key_cols = ['close_price', 'rsi', 'daily_return', 'ma_5', 'ma_20']
for col in key_cols:
    if col in df_all.columns:
        missing = df_all[col].isna().sum()
        pct = (missing / len(df_all)) * 100
        print(f"   {col}: {missing} ({pct:.1f}%)")

print("\n" + "=" * 60)
print("✅ VERIFICATION COMPLETED!")
print("=" * 60)
