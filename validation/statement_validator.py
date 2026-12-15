from sqlglot import exp


class StatementValidator:

    ALLOWED_ROOTS = (
        exp.Select,
        exp.Union,
        exp.Intersect,
        exp.Except
    )

    BLOCKED_NODES = {
        "Insert",
        "Update",
        "Delete",
        "Drop",
        "Create",
        "Alter",
        "TruncateTable",
        "Merge",
        "Command",
        "Copy",
        "Grant",
        "Revoke",
        "Transaction",
        "Commit",
        "Rollback",
        "Set",
        "Use",
        "Into",
        "Lock",
        "Execute",
        "Call"
    }

    def validate(self, statement):

        if not isinstance(
            statement,
            self.ALLOWED_ROOTS
        ):
            raise ValueError(
                "Only read-only SELECT queries are allowed."
            )

        for node in statement.walk():

            node_type = type(node).__name__

            if node_type in self.BLOCKED_NODES:

                raise ValueError(
                    f"Prohibited SQL operation: {node_type}"
                )

        return True