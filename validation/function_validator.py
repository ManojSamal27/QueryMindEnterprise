from sqlglot import exp


class FunctionValidator:

    ALLOWED_FUNCTIONS = {
        "COUNT",
        "SUM",
        "AVG",
        "MIN",
        "MAX",
        "COALESCE",
        "NULLIF",
        "LOWER",
        "UPPER",
        "LENGTH",
        "TRIM",
        "ROUND",
        "ABS",
        "CAST",
        "CASE",
        "IF",
        "EXTRACT",
        "CURRENT_DATE",
        "CURRENT_TIMESTAMP",
        "DATE_TRUNC",
        "TIMESTAMP_TRUNC",
        "STRING_AGG",
        "GROUP_CONCAT",
        "CONCAT",
        "SUBSTRING",
        "ROW_NUMBER",
        "RANK",
        "DENSE_RANK",
        "LAG",
        "LEAD",
        "EXISTS"
    }

    def validate(self, statement):

        for function in statement.find_all(exp.Func):

            if isinstance(function.parent, exp.Dot):

                raise ValueError(
                    "Schema-qualified functions are prohibited."
                )

            if isinstance(function, exp.Anonymous):

                name = function.name.upper()

            else:

                name = function.sql_name().upper()

            if name not in self.ALLOWED_FUNCTIONS:

                raise ValueError(
                    f"Unauthorized SQL function: {name}"
                )

        return True