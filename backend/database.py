# Database initialization and session management
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from pathlib import Path
from backend.models import Base
import logging

logger = logging.getLogger(__name__)

# Database path configuration
DB_PATH = os.getenv('DATABASE_PATH', './data/app.db')

def ensure_data_directory():
    """Create data directory if it doesn't exist"""
    data_dir = Path(DB_PATH).parent
    data_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Data directory ensured: {data_dir}")

def get_database_url():
    """Get SQLite database URL"""
    return f'sqlite:///{DB_PATH}'

def init_database():
    """
    Initialize database: create tables if they don't exist
    Returns engine instance
    """
    ensure_data_directory()
    
    database_url = get_database_url()
    logger.info(f"Initializing database at: {database_url}")
    
    # Create engine with check_same_thread=False for async compatibility
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
        echo=bool(os.getenv('DB_ECHO', False))  # Log SQL statements if DB_ECHO=True
    )
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created/verified")
    
    return engine

def get_db_session(engine):
    """
    Create a new database session
    Usage in FastAPI dependency injection
    """
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_session_factory(engine):
    """Get session factory for manual session creation"""
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Initialize database on module import
engine = init_database()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """
    FastAPI dependency for database sessions
    Usage:
        @app.get("/endpoint")
        def endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
