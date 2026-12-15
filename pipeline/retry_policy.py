
class RetryPolicy:

    CORRECTABLE_ERRORS = (
        "unknown column",
        "unknown table",
        "could not be resolved",
        "cannot resolve column",
        "ambiguous column",
        "unresolved column",
        "invalid column",
        "invalid table",
        "required keyword",
        "invalid expression",
        "parse error",
        "syntax error",
    )

    SECURITY_ERRORS = (
        "not allowed",
        "not permitted",
        "not approved",
        "unauthorized",
        "forbidden",
        "multiple statements",
        "read-only",
        "permission denied",
        "unsupported statement",
        "blocked",
        "prohibited",
    )

    def should_retry(self, errors: list[str]) -> bool:

        if not errors:
            return False

        for error in errors:

            message = error.lower()

            if any(
                keyword in message
                for keyword in self.SECURITY_ERRORS
            ):
                return False

            if not any(
                keyword in message
                for keyword in self.CORRECTABLE_ERRORS
            ):
                return False

        return True
