
import os
import json
import psycopg
from pathlib import Path
from dotenv import load_dotenv

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")


# Discover database tables
def discover_tables(cursor):

    cursor.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'iam'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """)

    return [row[0] for row in cursor.fetchall()]


# Discover columns for each table
def discover_columns(cursor, table_name):

    cursor.execute("""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'iam'
          AND table_name = %s
        ORDER BY ordinal_position;
    """, (table_name,))

    return [
        {
            "column": row[0],
            "data_type": row[1],
            "nullable": row[2] == "YES"
        }
        for row in cursor.fetchall()
    ]


# Discover primary keys
def discover_primary_keys(cursor, table_name):

    cursor.execute("""
        SELECT a.attname
        FROM pg_index i
        JOIN pg_class t ON t.oid = i.indrelid
        JOIN pg_namespace n ON n.oid = t.relnamespace
        JOIN LATERAL unnest(i.indkey)
            WITH ORDINALITY AS k(attnum, position)
            ON TRUE
        JOIN pg_attribute a
            ON a.attrelid = t.oid
            AND a.attnum = k.attnum
        WHERE i.indisprimary
          AND n.nspname = 'iam'
          AND t.relname = %s
        ORDER BY k.position;
    """, (table_name,))

    return [row[0] for row in cursor.fetchall()]


# Discover foreign key relationships
def discover_relationships(cursor):

    cursor.execute("""
        SELECT
            src.relname,
            sa.attname,
            tn.nspname,
            tgt.relname,
            ta.attname
        FROM pg_constraint c
        JOIN pg_class src ON src.oid = c.conrelid
        JOIN pg_namespace sn ON sn.oid = src.relnamespace
        JOIN pg_class tgt ON tgt.oid = c.confrelid
        JOIN pg_namespace tn ON tn.oid = tgt.relnamespace
        JOIN LATERAL unnest(c.conkey, c.confkey)
            AS k(src_col, tgt_col) ON TRUE
        JOIN pg_attribute sa
            ON sa.attrelid = src.oid
            AND sa.attnum = k.src_col
        JOIN pg_attribute ta
            ON ta.attrelid = tgt.oid
            AND ta.attnum = k.tgt_col
        WHERE c.contype = 'f'
          AND sn.nspname = 'iam'
        ORDER BY src.relname, sa.attname;
    """)

    return [
        {
            "source_table": row[0],
            "source_column": row[1],
            "target_schema": row[2],
            "target_table": row[3],
            "target_column": row[4]
        }
        for row in cursor.fetchall()
    ]


# Build complete schema catalogue
def build_schema_catalogue():

    if not DATABASE_URL:
        raise ValueError("DATABASE_URL is missing")

    catalogue = {
        "schema": "iam",
        "tables": {},
        "relationships": []
    }

    with psycopg.connect(
        DATABASE_URL,
        connect_timeout=10
    ) as conn:

        with conn.cursor() as cursor:

            tables = discover_tables(cursor)

            for table in tables:

                catalogue["tables"][table] = {
                    "columns": discover_columns(
                        cursor, table
                    ),
                    "primary_keys": discover_primary_keys(
                        cursor, table
                    )
                }

            catalogue["relationships"] = (
                discover_relationships(cursor)
            )

    return catalogue


# Main execution
if __name__ == "__main__":

    schema = build_schema_catalogue()

    output_file = BASE_DIR / "config" / "schema_catalogue.json"

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(output_file, "w", encoding="utf-8") as file:

        json.dump(schema, file, indent=4)

    print("Schema discovery completed successfully!")

    print("Tables discovered:", len(schema["tables"]))

    print(
        "Relationships discovered:",
        len(schema["relationships"])
    )

    print("Schema catalogue saved successfully!")
