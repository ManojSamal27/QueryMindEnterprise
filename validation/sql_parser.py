
import sqlglot

from sqlglot import exp
from sqlglot.errors import ParseError, TokenError


class SQLParser:

    def __init__(self, dialect: str = "postgres"):

        self.dialect = dialect

    def parse(self, sql: str) -> exp.Expression:

        # Step 1: Validate input
        if not isinstance(sql, str):

            raise ValueError(
                "SQL must be a string."
            )

        if not sql.strip():

            raise ValueError(
                "SQL query cannot be empty."
            )

        # Step 2: Parse SQL
        try:

            statements = sqlglot.parse(
                sql,
                read=self.dialect
            )

        except (ParseError, TokenError) as error:

            raise ValueError(
                f"SQL parsing failed: {error}"
            ) from error

        # Step 3: Reject multiple statements
        if len(statements) != 1:

            raise ValueError(
                "Exactly one SQL statement is allowed."
            )

        statement = statements[0]

        # Step 4: Validate parsed expression
        if statement is None:

            raise ValueError(
                "No valid SQL statement found."
            )

        # Reject unsupported generic commands
        if isinstance(statement, exp.Command):

            raise ValueError(
                "Unsupported SQL command."
            )

        # Step 5: Return the AST
        return statement


if __name__ == "__main__":

    parser = SQLParser()

    print("QueryMind Enterprise - SQL Parser")
    print("Type 'exit' to terminate.")

    while True:

        sql = input("\nEnter SQL: ")

        if sql.strip().lower() == "exit":

            break

        try:

            statement = parser.parse(sql)

            print("\nParsing Status: SUCCESS")

            print(
                "Statement Type:",
                type(statement).__name__
            )

            print("\nParsed SQL:")

            print(
                statement.sql(
                    dialect="postgres",
                    pretty=True
                )
            )

            print("\nAbstract Syntax Tree:")

            print(statement.dump())

        except ValueError as error:

            print("\nParsing Status: FAILED")
            print("Reason:", error)
