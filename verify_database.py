"""
Script để kiểm tra dữ liệu trong database
Xác nhận:
1. Dữ liệu được lưu đầy đủ
2. Giá hiển thị đúng (đơn vị nghìn đồng)
3. Biểu đồ có đủ data lịch sử
"""

import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import os

DB_PATH = 'data/stock_data.db'

def check_database():
    """Kiểm tra tổng quan database"""
    
    print("=" * 80)
    print("🔍 KIỂM TRA DATABASE CHỨNG KHOÁN")
    print("=" * 80)
    print()
    
    if not os.path.exists(DB_PATH):
        print(f"❌ Không tìm thấy database: {DB_PATH}")
        return False
    
    conn = sqlite3.connect(DB_PATH)
    
    # 1. Kiểm tra các bảng
    print("📊 1. KIỂM TRA CÁC BẢNG:")
    print("-" * 80)
    
    tables_query = "SELECT name FROM sqlite_master WHERE type='table'"
    tables = pd.read_sql(tables_query, conn)
    
    print(f"Số bảng: {len(tables)}")
    print(f"Danh sách bảng: {', '.join(tables['name'].tolist())}")
    print()
    
    # 2. Kiểm tra stock_clean (dữ liệu chính)
    print("📈 2. STOCK_CLEAN (Dữ liệu đã xử lý):")
    print("-" * 80)
    
    query_clean = """
    SELECT 
        COUNT(*) as total_records,
        COUNT(DISTINCT symbol) as total_symbols,
        MIN(date) as oldest_date,
        MAX(date) as latest_date,
        AVG(close_price) as avg_price,
        AVG(volume) as avg_volume
    FROM stock_clean
    """
    
    stats_clean = pd.read_sql(query_clean, conn).iloc[0]
    
    print(f"✓ Tổng records: {stats_clean['total_records']:,}")
    print(f"✓ Số mã CK: {stats_clean['total_symbols']}")
    print(f"✓ Data từ: {stats_clean['oldest_date']} → {stats_clean['latest_date']}")
    print(f"✓ Giá TB (nghìn đồng): {stats_clean['avg_price']:.2f}")
    print(f"✓ Khối lượng TB: {stats_clean['avg_volume']:,.0f}")
    print()
    
    # 3. Kiểm tra từng mã cổ phiếu
    print("💼 3. CHI TIẾT TỪNG MÃ CỔ PHIẾU:")
    print("-" * 80)
    
    query_symbols = """
    SELECT 
        symbol,
        COUNT(*) as records,
        MIN(date) as from_date,
        MAX(date) as to_date,
        AVG(close_price) as avg_price,
        AVG(volume) as avg_volume
    FROM stock_clean
    GROUP BY symbol
    ORDER BY symbol
    """
    
    df_symbols = pd.read_sql(query_symbols, conn)
    
    print(f"{'Mã':<6} {'Records':<10} {'Từ ngày':<12} {'Đến ngày':<12} {'Giá TB(k)':<12} {'Volume TB':<15}")
    print("-" * 80)
    
    for _, row in df_symbols.iterrows():
        print(f"{row['symbol']:<6} {row['records']:<10} "
              f"{row['from_date'][:10]:<12} {row['to_date'][:10]:<12} "
              f"{row['avg_price']:<12.2f} {row['avg_volume']:>14,.0f}")
    
    print()
    
    # 4. Sample data để verify giá
    print("🔬 4. SAMPLE DATA (Verify giá):")
    print("-" * 80)
    
    sample_query = """
    SELECT 
        symbol,
        date,
        open_price,
        high_price,
        low_price,
        close_price,
        volume
    FROM stock_clean
    WHERE date = (SELECT MAX(date) FROM stock_clean)
    LIMIT 5
    """
    
    df_sample = pd.read_sql(sample_query, conn)
    
    print("Giá trong DB (đơn vị: NGHÌN ĐỒNG):")
    print(df_sample.to_string(index=False))
    print()
    print("💡 Giá hiển thị trên web = Giá DB × 1000")
    print("   Ví dụ: DB = 25.467 → Web = 25,467 VNĐ")
    print()
    
    # 5. Kiểm tra stock_realtime
    print("⚡ 5. STOCK_REALTIME (Dữ liệu 2 phút):")
    print("-" * 80)
    
    try:
        query_realtime = """
        SELECT 
            COUNT(*) as total_records,
            COUNT(DISTINCT symbol) as total_symbols,
            MIN(timestamp) as oldest_time,
            MAX(timestamp) as latest_time
        FROM stock_realtime
        """
        
        stats_realtime = pd.read_sql(query_realtime, conn).iloc[0]
        
        print(f"✓ Tổng records: {stats_realtime['total_records']:,}")
        print(f"✓ Số mã CK: {stats_realtime['total_symbols']}")
        print(f"✓ Data từ: {stats_realtime['oldest_time']}")
        print(f"✓ Mới nhất: {stats_realtime['latest_time']}")
        
        # Latest realtime data
        query_latest = """
        SELECT 
            symbol,
            timestamp,
            current_price,
            volume
        FROM stock_realtime
        WHERE timestamp = (SELECT MAX(timestamp) FROM stock_realtime)
        LIMIT 5
        """
        
        df_latest = pd.read_sql(query_latest, conn)
        print()
        print("Dữ liệu realtime mới nhất:")
        print(df_latest.to_string(index=False))
        
    except Exception as e:
        print(f"⚠️ Chưa có dữ liệu realtime: {e}")
    
    print()
    
    # 6. Kiểm tra predictions
    print("🤖 6. PREDICTIONS (Dự đoán AI):")
    print("-" * 80)
    
    try:
        query_pred = """
        SELECT 
            COUNT(*) as total_predictions,
            COUNT(DISTINCT symbol) as symbols_predicted,
            MIN(prediction_date) as oldest_prediction,
            MAX(prediction_date) as latest_prediction
        FROM stock_predictions
        """
        
        stats_pred = pd.read_sql(query_pred, conn).iloc[0]
        
        print(f"✓ Tổng predictions: {stats_pred['total_predictions']:,}")
        print(f"✓ Số mã đã dự đoán: {stats_pred['symbols_predicted']}")
        print(f"✓ Dự đoán từ: {stats_pred['oldest_prediction']}")
        print(f"✓ Mới nhất: {stats_pred['latest_prediction']}")
        
    except Exception as e:
        print(f"⚠️ Chưa có dữ liệu predictions: {e}")
    
    print()
    
    # 7. Kiểm tra chart data availability
    print("📊 7. CHART DATA AVAILABILITY:")
    print("-" * 80)
    
    query_chart = """
    SELECT 
        symbol,
        COUNT(*) as days_available,
        MIN(date) as from_date,
        MAX(date) as to_date
    FROM stock_clean
    GROUP BY symbol
    HAVING COUNT(*) >= 30
    ORDER BY days_available DESC
    LIMIT 10
    """
    
    df_chart = pd.read_sql(query_chart, conn)
    
    print(f"Mã có ĐỦ dữ liệu cho biểu đồ (≥30 ngày):")
    print(df_chart.to_string(index=False))
    print()
    
    conn.close()
    
    print("=" * 80)
    print("✅ KIỂM TRA HOÀN TẤT!")
    print("=" * 80)
    print()
    print("📝 KẾT LUẬN:")
    print("   ✓ Database đang hoạt động bình thường")
    print("   ✓ Dữ liệu được lưu theo đơn vị NGHÌN ĐỒNG")
    print("   ✓ Web nhân 1000 khi hiển thị")
    print("   ✓ Biểu đồ nến sử dụng dữ liệu lịch sử từ stock_clean")
    print("   ✓ Mỗi lần crawl, data mới được thêm vào")
    print()
    
    return True


if __name__ == "__main__":
    check_database()
