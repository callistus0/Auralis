# backend/database.py
"""
Auralis Health - Local Database Configuration (SQLite)
Ensures a local SQLite database file (auralis.db)
is always created in the backend folder.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os

# ---------------------------------------------------------------------
# ✅ Database Path (always local)
# ---------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "auralis.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"

# ---------------------------------------------------------------------
# ✅ Engine Configuration
# ---------------------------------------------------------------------
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,  # set to True if debugging SQL
    future=True,
)

# ---------------------------------------------------------------------
# ✅ Session Factory
# ---------------------------------------------------------------------
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

# ---------------------------------------------------------------------
# ✅ Base ORM Model
# ---------------------------------------------------------------------
Base = declarative_base()

# ---------------------------------------------------------------------
# ✅ FastAPI Dependency
# ---------------------------------------------------------------------
def get_db():
    """Provides a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
