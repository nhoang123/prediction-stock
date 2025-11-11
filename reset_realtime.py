"""
Script để reset stock_realtime table - Xóa hết dữ liệu cũ
"""

import sqlite3

DB_PATH = 'data/stock_data.db'

def reset_realtime_table():
    """Xóa hết dữ liệu trong stock_realtime"""
    
    print("\n" + "="*70)
    print("🗑️  RESET STOCK_REALTIME TABLE")
    print("="*70)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Count before
    cursor.execute("SELECT COUNT(*) FROM stock_realtime")
    count_before = cursor.fetchone()[0]
    print(f"\n📊 Records before: {count_before}")
    
    # Delete all
    cursor.execute("DELETE FROM stock_realtime")
    conn.commit()
    
    # Count after
    cursor.execute("SELECT COUNT(*) FROM stock_realtime")
    count_after = cursor.fetchone()[0]
    
    conn.close()
    
    print(f"📊 Records after:  {count_after}")
    print(f"🗑️  Deleted:        {count_before}")
    print("\n✅ Table reset successfully!")
    print("="*70)
    print("\n💡 Now start the Flask app - it will crawl fresh data:")
    print("   python src/web/app.py")
    print("="*70)


if __name__ == '__main__':
    response = input("⚠️  This will DELETE ALL records in stock_realtime table. Continue? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        reset_realtime_table()
    else:
        print("\n❌ Reset cancelled.")
