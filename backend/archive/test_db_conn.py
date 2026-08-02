import os
import sys

# Add parent directory to path so app imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import engine, SessionLocal

def test_connection():
    print("Testing connection to PostgreSQL container...")
    try:
        # Attempt to connect and execute simple query
        with engine.connect() as conn:
            from sqlalchemy import text
            result = conn.execute(text("SELECT 1"))
            val = result.scalar()
            if val == 1:
                print("SUCCESS: Connection to PostgreSQL database was established successfully!")
            else:
                print(f"FAILED: Connection established, but returned unexpected value: {val}")
    except Exception as e:
        print(f"ERROR: Failed to connect to the database. Details: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_connection()
