
import os
import psycopg
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Retrieve database connection string
DATABASE_URL = os.getenv("DATABASE_URL")


def test_connection():

    if not DATABASE_URL:
        print("DATABASE_URL is missing from .env")
        return

    try:
        with psycopg.connect(
            DATABASE_URL,
            connect_timeout=10
        ) as conn:

            with conn.cursor() as cursor:

                cursor.execute("SELECT current_database();")
                database = cursor.fetchone()[0]

                cursor.execute("SELECT version();")
                version = cursor.fetchone()[0]

                print("Database connection successful!")
                print("Database:", database)
                print("PostgreSQL Version:", version)

    except psycopg.Error as error:
        print("Database connection failed!")
        print(error)


if __name__ == "__main__":
    test_connection()
