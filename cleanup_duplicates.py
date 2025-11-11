"""
Script để xóa các records duplicate trong stock_realtime table
Chỉ giữ lại record mới nhất cho mỗi (symbol, rounded_timestamp)
"""

import sqlite3
from datetime import datetime

DB_PATH = 'data/stock_data.db'

def cleanup_duplicates():
    """Xóa các records duplicate, chỉ giữ lại record mới nhất"""
    
    print("\n" + "="*70)
    print("🧹 CLEANUP DUPLICATE RECORDS")
    print("="*70)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Count total records before
    cursor.execute("SELECT COUNT(*) FROM stock_realtime")
    total_before = cursor.fetchone()[0]
    print(f"\n📊 Total records BEFORE: {total_before}")
    
    # 2. Count duplicates
    cursor.execute("""
    SELECT symbol, 
           strftime('%Y-%m-%d %H:%M', timestamp) as rounded_time,
           COUNT(*) as count
    FROM stock_realtime
    GROUP BY symbol, rounded_time
    HAVING count > 1
    """)
    
    duplicates = cursor.fetchall()
    print(f"⚠️  Duplicate groups found: {len(duplicates)}")
    
    if not duplicates:
        print("\n✅ No duplicates found! Database is clean.")
        conn.close()
        return
    
    # Show some examples
    print("\n📋 Examples of duplicates:")
    for symbol, rounded_time, count in duplicates[:5]:
        print(f"  - {symbol} at {rounded_time}: {count} records")
    
    # 3. Create temp table with unique records (keep latest)
    print("\n🔄 Creating cleaned table...")
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS stock_realtime_clean AS
    SELECT 
        symbol,
        MAX(id) as id,
        strftime('%Y-%m-%d %H:%M:00', MAX(timestamp)) as timestamp,
        current_price,
        open_price,
        high_price,
        low_price,
        volume,
        total_volume,
        change_percent,
        change_value,
        matched_volume,
        ceiling_price,
        floor_price,
        reference_price
    FROM (
        SELECT *,
               ROW_NUMBER() OVER (
                   PARTITION BY symbol, strftime('%Y-%m-%d %H:%M', timestamp)
                   ORDER BY timestamp DESC
               ) as rn
        FROM stock_realtime
    )
    WHERE rn = 1
    """)
    
    # 4. Drop old table and rename
    print("🗑️  Removing old table...")
    cursor.execute("DROP TABLE stock_realtime")
    
    print("📝 Renaming cleaned table...")
    cursor.execute("ALTER TABLE stock_realtime_clean RENAME TO stock_realtime")
    
    # 5. Recreate index
    print("🔧 Recreating index...")
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_realtime_symbol_time 
    ON stock_realtime(symbol, timestamp DESC)
    """)
    
    # 6. Count after
    cursor.execute("SELECT COUNT(*) FROM stock_realtime")
    total_after = cursor.fetchone()[0]
    
    conn.commit()
    conn.close()
    
    # Summary
    removed = total_before - total_after
    print("\n" + "="*70)
    print("✅ CLEANUP COMPLETED")
    print("="*70)
    print(f"📊 Total records BEFORE:  {total_before}")
    print(f"📊 Total records AFTER:   {total_after}")
    print(f"🗑️  Records removed:       {removed}")
    print(f"✨ Duplicates cleaned:    {len(duplicates)} groups")
    print("="*70)
    
    print("\n💡 Note: Future crawls will use rounded timestamps to prevent duplicates")


def show_current_stats():
    """Hiển thị thống kê hiện tại"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("\n" + "="*70)
    print("📊 CURRENT DATABASE STATISTICS")
    print("="*70)
    
    # Total records
    cursor.execute("SELECT COUNT(*) FROM stock_realtime")
    total = cursor.fetchone()[0]
    print(f"\n📈 Total records: {total}")
    
    # Unique symbols
    cursor.execute("SELECT COUNT(DISTINCT symbol) FROM stock_realtime")
    unique_symbols = cursor.fetchone()[0]
    print(f"🏷️  Unique symbols: {unique_symbols}")
    
    # Latest timestamp
    cursor.execute("SELECT MAX(timestamp) FROM stock_realtime")
    latest = cursor.fetchone()[0]
    print(f"⏰ Latest update: {latest}")
    
    # Records per symbol
    cursor.execute("""
    SELECT symbol, COUNT(*) as count
    FROM stock_realtime
    GROUP BY symbol
    ORDER BY count DESC
    LIMIT 10
    """)
    
    print("\n📋 Top 10 symbols by record count:")
    for symbol, count in cursor.fetchall():
        print(f"  {symbol}: {count} records")
    
    conn.close()
    print("="*70)


if __name__ == '__main__':
    import sys
    
    # Show current stats first
    show_current_stats()
    
    # Ask for confirmation
    print("\n⚠️  WARNING: This will remove duplicate records!")
    print("Only the latest record for each (symbol, minute) will be kept.")
    
    response = input("\nContinue? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        cleanup_duplicates()
        
        # Show stats after cleanup
        show_current_stats()
        
        print("\n✅ Done! You can now restart the Flask app.")
        print("   python src/web/app.py")
    else:
        print("\n❌ Cleanup cancelled.")
