
import os
import psycopg
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

with psycopg.connect(DATABASE_URL, connect_timeout=10) as conn:

    with conn.cursor() as cursor:

        print("\n--- DATABASE DETAILS ---")

        cursor.execute("""
            SELECT current_database(), current_user;
        """)

        print(cursor.fetchone())

        print("\n--- AVAILABLE SCHEMAS ---")

        cursor.execute("""
            SELECT schema_name
            FROM information_schema.schemata
            ORDER BY schema_name;
        """)

        for row in cursor.fetchall():
            print(row)

        print("\n--- AVAILABLE TABLES ---")

        cursor.execute("""
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema NOT IN (
                'pg_catalog',
                'information_schema'
            )
            AND table_type = 'BASE TABLE'
            ORDER BY table_schema, table_name;
        """)

        for row in cursor.fetchall():
            print(row)
