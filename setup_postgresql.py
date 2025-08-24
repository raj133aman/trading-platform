#!/usr/bin/env python3
"""
PostgreSQL setup script for EducateTrade platform.
This script creates the database user and database.
"""

import psycopg2
import os
from pathlib import Path

# PostgreSQL admin connection (you may need to adjust these credentials)
ADMIN_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'postgres',  # Connect to default postgres database
    'user': 'postgres',      # Default admin user
    'password': 'your_postgres_password'  # Change this to your actual password
}

# Database configuration for the application
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'educatetrade_db',
    'user': 'educatetrade_user',
    'password': 'educatetrade_password'
}

def setup_postgresql():
    """Set up PostgreSQL user and database."""
    try:
        # Connect as admin to create user and database
        print("Connecting to PostgreSQL as admin...")
        conn = psycopg2.connect(**ADMIN_CONFIG)
        conn.autocommit = True
        cursor = conn.cursor()
        
        print("Creating database user...")
        # Create user
        cursor.execute("""
            DO $$
            BEGIN
                IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'educatetrade_user') THEN
                    CREATE USER educatetrade_user WITH PASSWORD 'educatetrade_password';
                END IF;
            END
            $$;
        """)
        
        print("Creating database...")
        # Create database
        cursor.execute("""
            SELECT 'CREATE DATABASE educatetrade_db'
            WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'educatetrade_db')\gexec
        """)
        
        # Grant privileges
        print("Granting privileges...")
        cursor.execute("GRANT ALL PRIVILEGES ON DATABASE educatetrade_db TO educatetrade_user;")
        
        cursor.close()
        conn.close()
        
        print("PostgreSQL setup completed successfully!")
        return True
        
    except psycopg2.Error as e:
        print(f"PostgreSQL error: {e}")
        print("\nPlease make sure:")
        print("1. PostgreSQL is installed and running")
        print("2. You have the correct admin password")
        print("3. You can connect as the postgres user")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_connection():
    """Test the application database connection."""
    try:
        print("Testing application database connection...")
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"Connected successfully! PostgreSQL version: {version[0]}")
        cursor.close()
        conn.close()
        return True
    except psycopg2.Error as e:
        print(f"Connection test failed: {e}")
        return False

if __name__ == "__main__":
    print("Setting up PostgreSQL for EducateTrade...")
    
    # First, set up the database and user
    success = setup_postgresql()
    
    if success:
        # Test the connection
        if test_connection():
            print("\n✅ PostgreSQL setup completed!")
            print("You can now run the database schema setup.")
        else:
            print("\n❌ Connection test failed!")
    else:
        print("\n❌ PostgreSQL setup failed!")
        print("\nManual setup instructions:")
        print("1. Connect to PostgreSQL as admin:")
        print("   psql -U postgres")
        print("2. Create user:")
        print("   CREATE USER educatetrade_user WITH PASSWORD 'educatetrade_password';")
        print("3. Create database:")
        print("   CREATE DATABASE educatetrade_db;")
        print("4. Grant privileges:")
        print("   GRANT ALL PRIVILEGES ON DATABASE educatetrade_db TO educatetrade_user;") 