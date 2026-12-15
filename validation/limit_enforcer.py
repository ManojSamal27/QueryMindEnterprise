from sqlglot import exp


class LimitEnforcer:

    def __init__(self, max_rows=1000):

        if max_rows <= 0:
            raise ValueError("max_rows must be positive.")

        self.max_rows = max_rows

    def enforce(self, statement):

        statement = statement.copy()

        warnings = []

        existing_limit = statement.args.get("limit")

        if existing_limit is None:

            statement = statement.limit(self.max_rows)

            warnings.append(
                f"LIMIT {self.max_rows} added."
            )

        else:

            if not isinstance(existing_limit, exp.Limit):

                raise ValueError(
                    "Unsupported row limit syntax."
                )

            limit_value = existing_limit.expression

            if (
                not isinstance(limit_value, exp.Literal)
                or not limit_value.is_int
            ):

                raise ValueError(
                    "LIMIT must be an integer."
                )

            requested_rows = int(limit_value.this)

            if requested_rows < 0:

                raise ValueError(
                    "LIMIT cannot be negative."
                )

            if requested_rows > self.max_rows:

                statement = statement.limit(self.max_rows)

                warnings.append(
                    f"LIMIT reduced to {self.max_rows}."
                )

        return statement, warnings