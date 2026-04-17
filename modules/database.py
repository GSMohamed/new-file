"""
Database Configuration Module
Supports both SQLite (development) and PostgreSQL (production)
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

# Database configuration from environment
DB_TYPE = os.environ.get("DDE_DB_TYPE", "sqlite").lower()
DB_HOST = os.environ.get("DDE_DB_HOST", "localhost")
DB_PORT = os.environ.get("DDE_DB_PORT", "5432")
DB_NAME = os.environ.get("DDE_DB_NAME", "dde_platform")
DB_USER = os.environ.get("DDE_DB_USER", "")
DB_PASSWORD = os.environ.get("DDE_DB_PASSWORD", "")
DB_SSL_MODE = os.environ.get("DDE_DB_SSL_MODE", "require")

# SQLite configuration (fallback for development)
SQLITE_PATH = os.environ.get("DDE_DB_PATH", os.path.join(
    os.path.dirname(__file__), '..', 'data', 'platform.db'
))

def get_database_url():
    """Generate database URL based on configuration."""
    if DB_TYPE == "postgresql":
        if not DB_USER or not DB_PASSWORD:
            raise ValueError("PostgreSQL requires DDE_DB_USER and DDE_DB_PASSWORD environment variables")
        
        # Build connection string with SSL for production
        url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        
        # Add SSL mode for production security
        if DB_SSL_MODE:
            url += f"?sslmode={DB_SSL_MODE}"
        
        return url
    
    elif DB_TYPE == "sqlite":
        # Ensure directory exists
        os.makedirs(os.path.dirname(SQLITE_PATH), exist_ok=True)
        return f"sqlite:///{SQLITE_PATH}"
    
    else:
        raise ValueError(f"Unsupported database type: {DB_TYPE}")

def create_database_engine():
    """Create SQLAlchemy engine with appropriate configuration."""
    db_url = get_database_url()
    
    if DB_TYPE == "postgresql":
        # Production PostgreSQL configuration
        engine = create_engine(
            db_url,
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20,
            pool_timeout=30,
            pool_recycle=3600,
            pool_pre_ping=True,  # Verify connections before use
            echo=False
        )
    else:
        # Development SQLite configuration
        engine = create_engine(
            db_url,
            poolclass=NullPool,
            echo=False
        )
    
    return engine

# Create engine and session factory
engine = create_database_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_database():
    """Initialize database tables."""
    from modules.auth import Base
    Base.metadata.create_all(bind=engine)

def get_db():
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_connection():
    """Test database connectivity."""
    try:
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            return True, "Database connection successful"
    except Exception as e:
        return False, f"Database connection failed: {str(e)}"

def get_database_info():
    """Get current database configuration info (safe for logging)."""
    return {
        "type": DB_TYPE,
        "host": DB_HOST if DB_TYPE == "postgresql" else "local",
        "port": DB_PORT if DB_TYPE == "postgresql" else "N/A",
        "database": DB_NAME if DB_TYPE == "postgresql" else os.path.basename(SQLITE_PATH),
        "ssl_mode": DB_SSL_MODE if DB_TYPE == "postgresql" else "N/A"
    }
