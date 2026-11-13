"""
Database Connectivity Test Utility
Verifies connection to the local Dockerized PostgreSQL database.
"""
import psycopg2

DB_PARAMS = {
    "dbname": "football_db",
    "user": "postgres",
    "password": "postgres",
    "host": "localhost",
    "port": "5432"
}

def test_connection():
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor()
        cur.execute("SELECT version();")
        db_version = cur.fetchone()[0]
        
        cur.execute("SELECT current_database();")
        db_name = cur.fetchone()[0]

        print("PostgreSQL Database Connection Successful!")
        print(f"Connected Database: {db_name}")
        print(f"PostgreSQL Version: {db_version}")

        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False

if __name__ == "__main__":
    test_connection()
