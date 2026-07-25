from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

# Create engine with robust connection pooling to handle concurrent dashboard & drilldown requests
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=25,
    max_overflow=35,
    pool_timeout=30,
    pool_recycle=1800,
)

# Create sessionmaker
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base model class
Base = declarative_base()

# Dependency to get db session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
