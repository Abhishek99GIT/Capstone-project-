"""
Database initialization script for AutoGenPub+ Pro
Creates database and runs schema

Usage:
    python database/init_db.py
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "autogenpub_db")
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")


def create_database():
    """Create database if it doesn't exist"""
    print(f"Connecting to PostgreSQL server at {DB_HOST}:{DB_PORT}...")
    
    # Connect to default postgres database
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database="postgres"  # Connect to default database first
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()
    
    # Check if database exists
    cursor.execute(
        "SELECT 1 FROM pg_database WHERE datname = %s",
        (DB_NAME,)
    )
    exists = cursor.fetchone()
    
    if exists:
        print(f"Database '{DB_NAME}' already exists.")
        
        # Ask user if they want to recreate
        response = input(f"Do you want to DROP and recreate '{DB_NAME}'? (yes/no): ")
        if response.lower() in ['yes', 'y']:
            print(f"Dropping database '{DB_NAME}'...")
            cursor.execute(f"DROP DATABASE {DB_NAME}")
            print(f"Creating database '{DB_NAME}'...")
            cursor.execute(f"CREATE DATABASE {DB_NAME}")
            print(f"Database '{DB_NAME}' created successfully!")
        else:
            print("Using existing database.")
    else:
        print(f"Creating database '{DB_NAME}'...")
        cursor.execute(f"CREATE DATABASE {DB_NAME}")
        print(f"Database '{DB_NAME}' created successfully!")
    
    cursor.close()
    conn.close()


def run_schema():
    """Run schema.sql to create tables"""
    print(f"\nConnecting to database '{DB_NAME}'...")
    
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )
    cursor = conn.cursor()
    
    # Read schema file
    schema_path = Path(__file__).parent / "schema.sql"
    print(f"Reading schema from {schema_path}...")
    
    with open(schema_path, 'r', encoding='utf-8') as f:
        schema_sql = f.read()
    
    # Execute schema
    print("Creating tables...")
    cursor.execute(schema_sql)
    conn.commit()
    
    print("\n" + "="*70)
    print("DATABASE SETUP COMPLETE!")
    print("="*70)
    
    # Show table stats
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """)
    tables = cursor.fetchall()
    
    print(f"\nCreated {len(tables)} tables:")
    for table in tables:
        print(f"  - {table[0]}")
    
    cursor.close()
    conn.close()


def test_connection():
    """Test database connection and show sample queries"""
    print("\n" + "="*70)
    print("TESTING DATABASE CONNECTION")
    print("="*70)
    
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )
    cursor = conn.cursor()
    
    # Test query: Count faculty
    cursor.execute("SELECT COUNT(*) FROM faculty")
    faculty_count = cursor.fetchone()[0]
    print(f"\nFaculty count: {faculty_count}")
    
    # Test query: Show departments
    cursor.execute("SELECT department FROM department_stats ORDER BY department")
    departments = cursor.fetchall()
    print(f"\nDepartments configured: {[d[0] for d in departments]}")
    
    print("\n[SUCCESS] Database is ready to use!")
    
    cursor.close()
    conn.close()


if __name__ == "__main__":
    print("="*70)
    print("AutoGenPub+ Pro - Database Initialization")
    print("="*70)
    print(f"\nConfiguration:")
    print(f"  Host: {DB_HOST}")
    print(f"  Port: {DB_PORT}")
    print(f"  Database: {DB_NAME}")
    print(f"  User: {DB_USER}")
    print()
    
    try:
        # Step 1: Create database
        create_database()
        
        # Step 2: Run schema
        run_schema()
        
        # Step 3: Test connection
        test_connection()
        
    except psycopg2.Error as e:
        print(f"\n[ERROR] Database error: {e}")
        print("\nTroubleshooting:")
        print("  1. Ensure PostgreSQL is running")
        print("  2. Check credentials in .env file")
        print("  3. Verify user has CREATE DATABASE permission")
    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {e}")
