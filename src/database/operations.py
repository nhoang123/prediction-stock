"""
Database operations và utility functions
"""

from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
import pandas as pd
from datetime import datetime, timedelta

from .models import StockRaw, StockClean, StockPrediction, get_db


class DatabaseManager:
    """Class quản lý các operations với database"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ====== STOCK RAW OPERATIONS ======
    def insert_raw_data(self, data: List[dict]) -> int:
        """
        Insert dữ liệu thô vào bảng stock_raw
        Args:
            data: List các dict chứa dữ liệu chứng khoán
        Returns:
            Số records đã insert
        """
        stock_objects = []
        for item in data:
            stock_obj = StockRaw(
                symbol=item['symbol'],
                date=item['date'],
                open_price=item.get('open_price'),
                high_price=item.get('high_price'),
                low_price=item.get('low_price'),
                close_price=item.get('close_price'),
                volume=item.get('volume')
            )
            stock_objects.append(stock_obj)
        
        self.db.add_all(stock_objects)
        self.db.commit()
        return len(stock_objects)
    
    def get_raw_data(self, symbol: str = None, limit: int = None) -> List[StockRaw]:
        """Lấy dữ liệu thô từ database"""
        query = self.db.query(StockRaw)
        
        if symbol:
            query = query.filter(StockRaw.symbol == symbol)
        
        query = query.order_by(desc(StockRaw.date))
        
        if limit:
            query = query.limit(limit)
        
        return query.all()
    
    # ====== STOCK CLEAN OPERATIONS ======
    def insert_clean_data(self, data: List[dict]) -> int:
        """Insert dữ liệu đã xử lý vào bảng stock_clean"""
        stock_objects = []
        for item in data:
            stock_obj = StockClean(**item)
            stock_objects.append(stock_obj)
        
        self.db.add_all(stock_objects)
        self.db.commit()
        return len(stock_objects)
    
    def get_clean_data(self, symbol: str = None, days: int = None) -> pd.DataFrame:
        """
        Lấy dữ liệu đã xử lý dưới dạng DataFrame
        Args:
            symbol: Mã chứng khoán
            days: Số ngày gần nhất
        """
        query = self.db.query(StockClean)
        
        if symbol:
            query = query.filter(StockClean.symbol == symbol)
        
        if days:
            date_threshold = datetime.now() - timedelta(days=days)
            query = query.filter(StockClean.date >= date_threshold)
        
        query = query.order_by(StockClean.date)
        
        # Convert to DataFrame
        results = query.all()
        if not results:
            return pd.DataFrame()
        
        data = []
        for row in results:
            data.append({
                'symbol': row.symbol,
                'date': row.date,
                'open_price': row.open_price,
                'high_price': row.high_price,
                'low_price': row.low_price,
                'close_price': row.close_price,
                'volume': row.volume,
                'daily_return': row.daily_return,
                'ma_5': row.ma_5,
                'ma_20': row.ma_20,
                'volatility': row.volatility
            })
        
        return pd.DataFrame(data)
    
    # ====== PREDICTION OPERATIONS ======
    def save_prediction(self, prediction_data: dict) -> int:
        """Lưu kết quả dự đoán vào database"""
        prediction = StockPrediction(**prediction_data)
        self.db.add(prediction)
        self.db.commit()
        return prediction.id
    
    def get_latest_predictions(self, symbol: str = None, limit: int = 10) -> List[StockPrediction]:
        """Lấy các dự đoán gần nhất"""
        query = self.db.query(StockPrediction)
        
        if symbol:
            query = query.filter(StockPrediction.symbol == symbol)
        
        return query.order_by(desc(StockPrediction.created_at)).limit(limit).all()
    
    # ====== UTILITY OPERATIONS ======
    def get_available_symbols(self) -> List[str]:
        """Lấy danh sách tất cả mã chứng khoán có trong database"""
        result = self.db.query(StockClean.symbol).distinct().all()
        return [row[0] for row in result]
    
    def cleanup_old_data(self, days_to_keep: int = 365):
        """Xóa dữ liệu cũ hơn số ngày specified"""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        # Xóa dữ liệu raw cũ
        deleted_raw = self.db.query(StockRaw).filter(StockRaw.date < cutoff_date).delete()
        
        # Xóa predictions cũ  
        deleted_pred = self.db.query(StockPrediction).filter(StockPrediction.prediction_date < cutoff_date).delete()
        
        self.db.commit()
        return deleted_raw + deleted_pred


def get_database_manager() -> DatabaseManager:
    """Factory function để tạo DatabaseManager instance"""
    db = next(get_db())
    return DatabaseManager(db)