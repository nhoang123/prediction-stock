"""
User Authentication Models
"""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, ForeignKey, create_engine, desc
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os

Base = declarative_base()

class User(UserMixin, Base):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(120))
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    
    # Relationships
    viewing_history = relationship('ViewingHistory', back_populates='user', cascade='all, delete-orphan')
    watchlist = relationship('Watchlist', back_populates='user', cascade='all, delete-orphan')
    price_alerts = relationship('PriceAlert', back_populates='user', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if password matches hash"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class ViewingHistory(Base):
    """Stock viewing history model"""
    __tablename__ = 'viewing_history'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    stock_name = Column(String(120))
    current_price = Column(Float)
    price_change = Column(Float)
    viewed_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationship
    user = relationship('User', back_populates='viewing_history')
    
    def __repr__(self):
        return f'<ViewingHistory {self.user_id}:{self.symbol} at {self.viewed_at}>'


class Watchlist(Base):
    """User watchlist model"""
    __tablename__ = 'watchlist'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    stock_name = Column(String(120))
    added_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    user = relationship('User', back_populates='watchlist')
    
    def __repr__(self):
        return f'<Watchlist {self.user_id}:{self.symbol}>'


class PriceAlert(Base):
    """Price alert model"""
    __tablename__ = 'price_alerts'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    stock_name = Column(String(120))
    alert_type = Column(String(20), nullable=False)  # 'above' or 'below'
    target_price = Column(Float, nullable=False)
    current_price = Column(Float)
    is_active = Column(Boolean, default=True, index=True)
    triggered_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    user = relationship('User', back_populates='price_alerts')
    
    def __repr__(self):
        return f'<PriceAlert {self.user_id}:{self.symbol} {self.alert_type} {self.target_price}>'


def init_user_db():
    """Initialize user database"""
    db_path = os.path.join('data', 'users.db')
    db_url = f'sqlite:///{os.path.abspath(db_path)}'
    
    engine = create_engine(db_url, echo=False)
    Base.metadata.create_all(engine)
    
    print(f"✅ User database initialized at: {db_path}")
    return engine


def get_user_session():
    """Get database session for user operations"""
    db_path = os.path.join('data', 'users.db')
    db_url = f'sqlite:///{os.path.abspath(db_path)}'
    
    engine = create_engine(db_url, echo=False)
    Session = sessionmaker(bind=engine)
    return Session()


def add_viewing_history(user_id, symbol, stock_name=None, current_price=None, price_change=None):
    """Add a stock viewing history record"""
    session = get_user_session()
    try:
        # Check if already viewed today
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        existing = session.query(ViewingHistory).filter(
            ViewingHistory.user_id == user_id,
            ViewingHistory.symbol == symbol,
            ViewingHistory.viewed_at >= today_start
        ).first()
        
        if existing:
            # Update existing record with latest data
            existing.viewed_at = datetime.utcnow()
            if current_price:
                existing.current_price = current_price
            if price_change:
                existing.price_change = price_change
        else:
            # Create new history record
            history = ViewingHistory(
                user_id=user_id,
                symbol=symbol,
                stock_name=stock_name or symbol,
                current_price=current_price,
                price_change=price_change
            )
            session.add(history)
        
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        print(f"Error adding viewing history: {e}")
        return False
    finally:
        session.close()


def get_user_viewing_history(user_id, limit=10):
    """Get user's viewing history"""
    session = get_user_session()
    try:
        history = session.query(ViewingHistory).filter(
            ViewingHistory.user_id == user_id
        ).order_by(desc(ViewingHistory.viewed_at)).limit(limit).all()
        
        # Convert to dict
        result = []
        for h in history:
            result.append({
                'id': h.id,
                'symbol': h.symbol,
                'stock_name': h.stock_name,
                'current_price': h.current_price,
                'price_change': h.price_change,
                'viewed_at': h.viewed_at
            })
        
        return result
    except Exception as e:
        print(f"Error getting viewing history: {e}")
        return []
    finally:
        session.close()


def get_most_viewed_stocks(user_id, limit=5):
    """Get most frequently viewed stocks by user"""
    session = get_user_session()
    try:
        from sqlalchemy import func
        
        result = session.query(
            ViewingHistory.symbol,
            ViewingHistory.stock_name,
            func.count(ViewingHistory.id).label('view_count'),
            func.max(ViewingHistory.viewed_at).label('last_viewed')
        ).filter(
            ViewingHistory.user_id == user_id
        ).group_by(
            ViewingHistory.symbol
        ).order_by(
            desc('view_count')
        ).limit(limit).all()
        
        # Convert to dict
        stocks = []
        for r in result:
            stocks.append({
                'symbol': r.symbol,
                'stock_name': r.stock_name,
                'view_count': r.view_count,
                'last_viewed': r.last_viewed
            })
        
        return stocks
    except Exception as e:
        print(f"Error getting most viewed stocks: {e}")
        return []
    finally:
        session.close()


# ==================== WATCHLIST FUNCTIONS ====================

def add_to_watchlist(user_id, symbol, stock_name=None):
    """Add stock to user's watchlist"""
    session = get_user_session()
    try:
        # Check if already in watchlist
        existing = session.query(Watchlist).filter(
            Watchlist.user_id == user_id,
            Watchlist.symbol == symbol
        ).first()
        
        if existing:
            return {'success': False, 'message': 'Đã có trong danh sách theo dõi'}
        
        # Add to watchlist
        watchlist_item = Watchlist(
            user_id=user_id,
            symbol=symbol,
            stock_name=stock_name or symbol
        )
        session.add(watchlist_item)
        session.commit()
        
        return {'success': True, 'message': 'Đã thêm vào danh sách theo dõi'}
    except Exception as e:
        session.rollback()
        print(f"Error adding to watchlist: {e}")
        return {'success': False, 'message': str(e)}
    finally:
        session.close()


def remove_from_watchlist(user_id, symbol):
    """Remove stock from user's watchlist"""
    session = get_user_session()
    try:
        item = session.query(Watchlist).filter(
            Watchlist.user_id == user_id,
            Watchlist.symbol == symbol
        ).first()
        
        if not item:
            return {'success': False, 'message': 'Không tìm thấy trong danh sách'}
        
        session.delete(item)
        session.commit()
        
        return {'success': True, 'message': 'Đã xóa khỏi danh sách theo dõi'}
    except Exception as e:
        session.rollback()
        print(f"Error removing from watchlist: {e}")
        return {'success': False, 'message': str(e)}
    finally:
        session.close()


def get_user_watchlist(user_id):
    """Get user's watchlist"""
    session = get_user_session()
    try:
        items = session.query(Watchlist).filter(
            Watchlist.user_id == user_id
        ).order_by(Watchlist.symbol).all()
        
        result = []
        for item in items:
            result.append({
                'id': item.id,
                'symbol': item.symbol,
                'stock_name': item.stock_name,
                'added_at': item.added_at
            })
        
        return result
    except Exception as e:
        print(f"Error getting watchlist: {e}")
        return []
    finally:
        session.close()


def is_in_watchlist(user_id, symbol):
    """Check if stock is in user's watchlist"""
    session = get_user_session()
    try:
        exists = session.query(Watchlist).filter(
            Watchlist.user_id == user_id,
            Watchlist.symbol == symbol
        ).first()
        return exists is not None
    except Exception as e:
        print(f"Error checking watchlist: {e}")
        return False
    finally:
        session.close()


# ==================== PRICE ALERT FUNCTIONS ====================

def create_price_alert(user_id, symbol, alert_type, target_price, stock_name=None, current_price=None):
    """Create a new price alert"""
    session = get_user_session()
    try:
        alert = PriceAlert(
            user_id=user_id,
            symbol=symbol,
            stock_name=stock_name or symbol,
            alert_type=alert_type,
            target_price=target_price,
            current_price=current_price
        )
        session.add(alert)
        session.commit()
        
        return {'success': True, 'message': 'Đã tạo cảnh báo giá', 'alert_id': alert.id}
    except Exception as e:
        session.rollback()
        print(f"Error creating price alert: {e}")
        return {'success': False, 'message': str(e)}
    finally:
        session.close()


def get_user_alerts(user_id, active_only=True):
    """Get user's price alerts"""
    session = get_user_session()
    try:
        query = session.query(PriceAlert).filter(PriceAlert.user_id == user_id)
        
        if active_only:
            query = query.filter(PriceAlert.is_active == True)
        
        alerts = query.order_by(desc(PriceAlert.created_at)).all()
        
        result = []
        for alert in alerts:
            result.append({
                'id': alert.id,
                'symbol': alert.symbol,
                'stock_name': alert.stock_name,
                'alert_type': alert.alert_type,
                'target_price': alert.target_price,
                'current_price': alert.current_price,
                'is_active': alert.is_active,
                'triggered_at': alert.triggered_at,
                'created_at': alert.created_at
            })
        
        return result
    except Exception as e:
        print(f"Error getting alerts: {e}")
        return []
    finally:
        session.close()


def delete_price_alert(user_id, alert_id):
    """Delete a price alert"""
    session = get_user_session()
    try:
        alert = session.query(PriceAlert).filter(
            PriceAlert.id == alert_id,
            PriceAlert.user_id == user_id
        ).first()
        
        if not alert:
            return {'success': False, 'message': 'Không tìm thấy cảnh báo'}
        
        session.delete(alert)
        session.commit()
        
        return {'success': True, 'message': 'Đã xóa cảnh báo'}
    except Exception as e:
        session.rollback()
        print(f"Error deleting alert: {e}")
        return {'success': False, 'message': str(e)}
    finally:
        session.close()


def check_and_trigger_alerts():
    """Check all active alerts and trigger if conditions met"""
    session = get_user_session()
    triggered_alerts = []
    
    try:
        # Get all active alerts
        alerts = session.query(PriceAlert).filter(PriceAlert.is_active == True).all()
        
        for alert in alerts:
            # Here you would fetch current price from your stock database
            # For now, we'll skip the actual check
            # In real implementation, compare alert.current_price with alert.target_price
            pass
        
        return triggered_alerts
    except Exception as e:
        print(f"Error checking alerts: {e}")
        return []
    finally:
        session.close()


if __name__ == "__main__":
    # Initialize database
    print("=" * 60)
    print("🔧 INITIALIZING USER DATABASE")
    print("=" * 60)
    
    engine = init_user_db()
    
    # Create admin user if not exists
    session = get_user_session()
    
    admin = session.query(User).filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@stockprediction.com',
            full_name='Administrator',
            is_admin=True
        )
        admin.set_password('admin123')  # Change this in production!
        session.add(admin)
        session.commit()
        print("\n✅ Admin user created:")
        print("   Username: admin")
        print("   Password: admin123")
        print("   ⚠️ Please change password after first login!")
    else:
        print("\n✅ Admin user already exists")
    
    session.close()
    
    print("\n" + "=" * 60)
    print("✅ User database ready!")
    print("=" * 60)
