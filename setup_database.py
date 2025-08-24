#!/usr/bin/env python3
"""
Database setup script for EducateTrade platform.
This script creates all the necessary tables and sample data.
"""

import psycopg2
import os
from pathlib import Path

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'my_project',
    'user': 'educatetrade_user',
    'password': 'aman123'
}

def read_sql_file(file_path):
    """Read SQL file content."""
    with open(file_path, 'r') as file:
        return file.read()

def setup_database():
    """Set up the database with all tables and sample data."""
    try:
        # Connect to PostgreSQL
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        print("Connected to PostgreSQL database successfully!")
        
        # Read and execute the SQL schema
        schema_file = Path(__file__).parent / 'database_schema.sql'
        if schema_file.exists():
            sql_content = read_sql_file(schema_file)
            print("Executing database schema...")
            cursor.execute(sql_content)
            conn.commit()
            print("Database schema created successfully!")
        else:
            print("Error: database_schema.sql file not found!")
            return False
        
        # Close connection
        cursor.close()
        conn.close()
        
        print("Database setup completed successfully!")
        return True
        
    except psycopg2.Error as e:
        print(f"Database error: {e}")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("Setting up EducateTrade database...")
    success = setup_database()
    
    if success:
        print("\n✅ Database setup completed!")
        print("You can now run Django migrations and start the server.")
    else:
        print("\n❌ Database setup failed!")
        print("Please check your PostgreSQL connection and try again.") 