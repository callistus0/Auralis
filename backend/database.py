# backend/database.py
"""
Auralis Health - Local Database Configuration (SQLite)
Creates a local SQLite database file (auralis.db) in the backend folder.
"""

import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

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
    echo=False,
    future=True,
)

# Optional but good: enable foreign key constraints in SQLite
@event.listens_for(engine, "connect")
def _enable_sqlite_fk(dbapi_connection, connection_record):
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()
    except Exception:
        pass

# ---------------------------------------------------------------------
# ✅ Session Factory
# ---------------------------------------------------------------------
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)

# ---------------------------------------------------------------------
# ✅ Base ORM Model
# ---------------------------------------------------------------------
Base = declarative_base()

# ---------------------------------------------------------------------
# ✅ FastAPI Dependency
# ---------------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------------------------------------------------------------
# ✅ Create Tables Helper
# ---------------------------------------------------------------------
def init_db():
    # Import models so SQLAlchemy knows them before create_all
    from backend import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
