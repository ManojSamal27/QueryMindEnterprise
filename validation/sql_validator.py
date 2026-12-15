from validation.validation_result import ValidationResult
from validation.sql_parser import SQLParser
from validation.statement_validator import StatementValidator
from validation.schema_validator import SchemaValidator
from validation.function_validator import FunctionValidator
from validation.limit_enforcer import LimitEnforcer


class SQLValidator:

    def __init__(self, max_rows=1000):

        self.parser = SQLParser()

        self.statement_validator = StatementValidator()

        self.schema_validator = SchemaValidator()

        self.function_validator = FunctionValidator()

        self.limit_enforcer = LimitEnforcer(max_rows)

    def validate(self, sql):

        result = ValidationResult(
            is_valid=False,
            original_sql=sql
        )

        try:

            statement = self.parser.parse(sql)

            self.statement_validator.validate(statement)

            self.function_validator.validate(statement)

            schema_result = (
                self.schema_validator.validate(statement)
            )

            statement = schema_result["statement"]

            result.tables = schema_result["tables"]

            result.columns = schema_result["columns"]

            self.statement_validator.validate(statement)

            self.function_validator.validate(statement)

            statement, warnings = (
                self.limit_enforcer.enforce(statement)
            )

            result.validated_sql = statement.sql(
                dialect="postgres",
                pretty=True
            )

            result.warnings.extend(warnings)

            result.is_valid = True

        except Exception as error:

            result.errors.append(str(error))

        return result


if __name__ == "__main__":

    validator = SQLValidator()

    print("QueryMind Enterprise - SQL Validator")
    print("Type 'exit' to terminate.")

    while True:

        sql = input("\nEnter SQL: ")

        if sql.strip().lower() == "exit":
            break

        result = validator.validate(sql)

        print(
            "\nValidation:",
            "PASSED" if result.is_valid else "FAILED"
        )

        if result.is_valid:

            print("\nValidated SQL:")
            print(result.validated_sql)

            print("\nTables:", result.tables)

            print("\nColumns:", result.columns)

            print("\nWarnings:", result.warnings)

        else:

            print("\nErrors:", result.errors)