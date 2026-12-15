from sqlglot import exp
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import traverse_scope

from schema.catalogue_loader import (
    load_schema_catalogue
)


class SchemaValidator:

    def __init__(self):

        self.catalogue = load_schema_catalogue()

        self.schema_name = self.catalogue["schema"]

        self.tables = self.catalogue["tables"]

        self.sqlglot_schema = {
            self.schema_name: {
                table_name: {
                    column["column"]: column["data_type"]
                    for column in metadata["columns"]
                }
                for table_name, metadata
                in self.tables.items()
            }
        }

    def validate(self, statement):

        referenced_tables = set()

        for scope in traverse_scope(statement):

            for _, (_, source) in (
                scope.selected_sources.items()
            ):

                if not isinstance(source, exp.Table):
                    continue

                if not isinstance(
                    source.this, exp.Identifier
                ):
                    raise ValueError(
                        "Table functions are not allowed."
                    )

                if source.catalog:
                    raise ValueError(
                        "Cross-database access is prohibited."
                    )

                if source.db != self.schema_name:

                    raise ValueError(
                        f"Unauthorized schema: {source.db}"
                    )

                if source.name not in self.tables:

                    raise ValueError(
                        f"Unknown table: {source.name}"
                    )

                referenced_tables.add(
                    f"{source.db}.{source.name}"
                )

        if not referenced_tables:

            raise ValueError(
                "Query must reference an approved IAM table."
            )

        try:

            qualified = qualify(
                statement.copy(),
                dialect="postgres",
                schema=self.sqlglot_schema,
                validate_qualify_columns=True
            )

        except Exception as error:

            raise ValueError(
                f"Column validation failed: {error}"
            ) from error

        columns = sorted({
            column.sql(dialect="postgres")
            for column in qualified.find_all(exp.Column)
        })

        return {
            "statement": qualified,
            "tables": sorted(referenced_tables),
            "columns": columns
        }