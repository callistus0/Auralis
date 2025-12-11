# backend/create_tables.py
import sys, os

# Ensure correct path resolution (so backend modules can be imported)
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import Base, engine
import backend.models  # ✅ ensures all models are imported before table creation

print("🛠️ Creating all tables in the database...")
Base.metadata.create_all(bind=engine)
print("✅ Tables created successfully!")
