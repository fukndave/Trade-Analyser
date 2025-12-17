import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

DATABASE_URL = os.environ.get('DATABASE_URL')

engine = create_engine(DATABASE_URL) if DATABASE_URL else None
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine) if engine else None
Base = declarative_base()

trade_tags = Table(
    'trade_tags',
    Base.metadata,
    Column('trade_id', Integer, ForeignKey('trades.id', ondelete='CASCADE')),
    Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'))
)


class Trade(Base):
    __tablename__ = 'trades'
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(10), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    side = Column(String(10), nullable=False)
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    amount = Column(Float, default=0.0)
    pnl = Column(Float, default=0.0)
    notes = Column(Text, default='')
    setup = Column(String(100), default='')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    tags = relationship('Tag', secondary=trade_tags, back_populates='trades')


class Tag(Base):
    __tablename__ = 'tags'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    color = Column(String(20), default='#3498db')
    created_at = Column(DateTime, default=datetime.utcnow)
    
    trades = relationship('Trade', secondary=trade_tags, back_populates='tags')


def init_db():
    """Initialize the database tables."""
    if engine:
        Base.metadata.create_all(bind=engine)


def get_session():
    """Get a database session."""
    if SessionLocal:
        return SessionLocal()
    return None


def save_trades(df):
    """Save trades DataFrame to database."""
    session = get_session()
    if not session:
        return False
    
    try:
        for _, row in df.iterrows():
            existing = session.query(Trade).filter(
                Trade.symbol == row['symbol'],
                Trade.date == row['date'],
                Trade.side == row['side'],
                Trade.quantity == row['quantity'],
                Trade.price == row['price']
            ).first()
            
            if not existing:
                trade = Trade(
                    symbol=row['symbol'],
                    date=row['date'],
                    side=row['side'],
                    quantity=row['quantity'],
                    price=row['price'],
                    amount=row.get('amount', 0.0),
                    pnl=row.get('pnl', 0.0)
                )
                session.add(trade)
        
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def load_trades():
    """Load all trades from database as DataFrame."""
    import pandas as pd
    
    session = get_session()
    if not session:
        return pd.DataFrame()
    
    try:
        trades = session.query(Trade).order_by(Trade.date).all()
        
        if not trades:
            return pd.DataFrame()
        
        data = []
        for trade in trades:
            tag_names = [tag.name for tag in trade.tags]
            data.append({
                'id': trade.id,
                'symbol': trade.symbol,
                'date': trade.date,
                'side': trade.side,
                'quantity': trade.quantity,
                'price': trade.price,
                'amount': trade.amount,
                'pnl': trade.pnl,
                'notes': trade.notes or '',
                'setup': trade.setup or '',
                'tags': ', '.join(tag_names)
            })
        
        return pd.DataFrame(data)
    finally:
        session.close()


def update_trade_notes(trade_id, notes, setup=None):
    """Update trade notes and setup."""
    session = get_session()
    if not session:
        return False
    
    try:
        trade = session.query(Trade).filter(Trade.id == trade_id).first()
        if trade:
            trade.notes = notes
            if setup is not None:
                trade.setup = setup
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def add_tag_to_trade(trade_id, tag_name, color='#3498db'):
    """Add a tag to a trade."""
    session = get_session()
    if not session:
        return False
    
    try:
        tag = session.query(Tag).filter(Tag.name == tag_name).first()
        if not tag:
            tag = Tag(name=tag_name, color=color)
            session.add(tag)
            session.flush()
        
        trade = session.query(Trade).filter(Trade.id == trade_id).first()
        if trade and tag not in trade.tags:
            trade.tags.append(tag)
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def remove_tag_from_trade(trade_id, tag_name):
    """Remove a tag from a trade."""
    session = get_session()
    if not session:
        return False
    
    try:
        trade = session.query(Trade).filter(Trade.id == trade_id).first()
        tag = session.query(Tag).filter(Tag.name == tag_name).first()
        
        if trade and tag and tag in trade.tags:
            trade.tags.remove(tag)
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def get_all_tags():
    """Get all tags."""
    session = get_session()
    if not session:
        return []
    
    try:
        tags = session.query(Tag).all()
        return [{'id': t.id, 'name': t.name, 'color': t.color} for t in tags]
    finally:
        session.close()


def delete_trade(trade_id):
    """Delete a trade."""
    session = get_session()
    if not session:
        return False
    
    try:
        trade = session.query(Trade).filter(Trade.id == trade_id).first()
        if trade:
            session.delete(trade)
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def clear_all_trades():
    """Clear all trades from database."""
    session = get_session()
    if not session:
        return False
    
    try:
        session.query(Trade).delete()
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()
