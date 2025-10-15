"""
Database models và schemas cho dự án chứng khoán
Sử dụng SQLAlchemy để tương tác với SQLite database
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/stock_data.db")

# Create database engine
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class StockRaw(Base):
    """Model cho dữ liệu chứng khoán thô từ crawl"""
    __tablename__ = "stock_raw"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), nullable=False, index=True)  # Mã chứng khoán (VCB, VIC, etc.)
    date = Column(DateTime, nullable=False, index=True)      # Ngày giao dịch
    open_price = Column(Float, nullable=True)               # Giá mở cửa
    high_price = Column(Float, nullable=True)               # Giá cao nhất
    low_price = Column(Float, nullable=True)                # Giá thấp nhất
    close_price = Column(Float, nullable=True)              # Giá đóng cửa
    volume = Column(Integer, nullable=True)                 # Khối lượng giao dịch
    created_at = Column(DateTime, default=datetime.utcnow) # Thời gian crawl


class StockClean(Base):
    """Model cho dữ liệu chứng khoán đã xử lý"""
    __tablename__ = "stock_clean"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    open_price = Column(Float, nullable=False)
    high_price = Column(Float, nullable=False)
    low_price = Column(Float, nullable=False)
    close_price = Column(Float, nullable=False)
    volume = Column(Integer, nullable=False)
    
    # Features đã tính toán
    daily_return = Column(Float, nullable=True)             # % thay đổi hàng ngày
    ma_5 = Column(Float, nullable=True)                     # Moving average 5 ngày
    ma_20 = Column(Float, nullable=True)                    # Moving average 20 ngày
    volatility = Column(Float, nullable=True)               # Độ biến động
    
    created_at = Column(DateTime, default=datetime.utcnow)


class StockPrediction(Base):
    """Model cho kết quả dự đoán từ Gemini AI"""
    __tablename__ = "stock_predictions"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    prediction_date = Column(DateTime, nullable=False)      # Ngày dự đoán
    current_price = Column(Float, nullable=False)           # Giá hiện tại
    predicted_price = Column(Float, nullable=False)         # Giá dự đoán
    prediction_period = Column(String(20), nullable=False)  # Kỳ hạn dự đoán (1day, 1week, etc.)
    confidence_score = Column(Float, nullable=True)         # Độ tin cậy (0-1)
    gemini_response = Column(Text, nullable=True)           # Response đầy đủ từ Gemini
    
    created_at = Column(DateTime, default=datetime.utcnow)


def create_tables():
    """Tạo tất cả tables trong database"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency để lấy database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


if __name__ == "__main__":
    # Tạo tables khi chạy file này trực tiếp
    create_tables()
    print("✅ Database tables created successfully!")