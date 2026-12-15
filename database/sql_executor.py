
import os
import time

from pathlib import Path

import psycopg

from psycopg.rows import dict_row
from dotenv import load_dotenv

from database.query_result import QueryResult
from validation.sql_validator import SQLValidator


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class SQLExecutor:

    def __init__(self):

        self.database_url = os.getenv(
            "READ_ONLY_DATABASE_URL"
        )

        if not self.database_url:

            raise ValueError(
                "READ_ONLY_DATABASE_URL is missing."
            )

        self.max_rows = int(
            os.getenv("MAX_QUERY_ROWS", "1000")
        )

        self.timeout_ms = int(
            os.getenv("QUERY_TIMEOUT_MS", "10000")
        )

        if self.max_rows <= 0 or self.timeout_ms <= 0:

            raise ValueError(
                "Invalid execution configuration."
            )

        self.validator = SQLValidator(
            max_rows=self.max_rows
        )

    def execute(self, sql: str) -> QueryResult:

        start_time = time.perf_counter()

        # Independently validate before execution
        validation = self.validator.validate(sql)

        if not validation.is_valid:

            return QueryResult(
                success=False,
                sql=sql,
                error="; ".join(validation.errors)
            )

        safe_sql = validation.validated_sql

        try:

            with psycopg.connect(
                self.database_url,
                connect_timeout=10,
                row_factory=dict_row
            ) as connection:

                # Enforce read-only transactions
                connection.read_only = True

                with connection.cursor() as cursor:

                    # Verify database identity
                    cursor.execute(
                        "SELECT current_user AS username"
                    )

                    user = cursor.fetchone()

                    if user["username"] != "querymind_reader":

                        raise PermissionError(
                            "Unexpected database user."
                        )

                    # Configure safe search path
                    cursor.execute(
                        "SET LOCAL search_path TO pg_catalog"
                    )

                    # Configure query timeout
                    cursor.execute(
                        """
                        SELECT set_config(
                            'statement_timeout',
                            %s,
                            true
                        )
                        """,
                        (str(self.timeout_ms),)
                    )

                    cursor.execute(
                        """
                        SELECT set_config(
                            'lock_timeout',
                            '3000',
                            true
                        )
                        """
                    )

                    # Verify transaction protection
                    cursor.execute(
                        "SHOW transaction_read_only"
                    )

                    setting = cursor.fetchone()

                    if setting["transaction_read_only"] != "on":

                        raise PermissionError(
                            "Read-only transaction required."
                        )

                    # Execute validated SQL
                    cursor.execute(safe_sql)

                    columns = [
                        column.name
                        for column in cursor.description
                    ]

                    rows = cursor.fetchmany(
                        self.max_rows
                    )

            execution_time = round(
                time.perf_counter() - start_time,
                2
            )

            return QueryResult(
                success=True,
                sql=safe_sql,
                columns=columns,
                rows=rows,
                row_count=len(rows),
                execution_time=execution_time
            )

        except psycopg.errors.QueryCanceled:

            return QueryResult(
                success=False,
                sql=safe_sql,
                error="Database query timed out."
            )

        except psycopg.Error as error:

            return QueryResult(
                success=False,
                sql=safe_sql,
                error=(
                    f"Error Type: {type(error).__name__}\n"
                    f"SQLSTATE: {error.sqlstate}\n"
                    f"Error Details: {str(error)}"
                )
            )

        except Exception as error:

            return QueryResult(
                success=False,
                sql=safe_sql,
                error=str(error)
            )


if __name__ == "__main__":

    executor = SQLExecutor()

    print("QueryMind Enterprise - SQL Executor")
    print("Type 'exit' to terminate.")

    while True:

        sql = input("\nEnter SQL: ")

        if sql.strip().lower() == "exit":
            break

        result = executor.execute(sql)

        if result.success:

            print("\nExecution: SUCCESS")
            print("Columns:", result.columns)

            print("\nResults:")

            for row in result.rows:
                print(row)

            print("\nRows returned:", result.row_count)

            print(
                "Execution time:",
                result.execution_time,
                "seconds"
            )

        else:

            print("\nExecution: FAILED")
            print("Error:", result.error)
