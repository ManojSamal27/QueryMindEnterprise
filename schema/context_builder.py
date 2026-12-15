
from schema.catalogue_loader import load_schema_catalogue
from schema.schema_retriever import SchemaRetriever
from schema.relationship_resolver import RelationshipResolver
from schema.business_rule_engine import BusinessRuleEngine


class ContextBuilder:

    def __init__(self):

        self.catalogue = load_schema_catalogue()

        self.retriever = SchemaRetriever()

        self.resolver = RelationshipResolver()

        self.rule_engine = BusinessRuleEngine()

    def build_context(self, question):

        # Step 1: Retrieve relevant tables
        retrieved = self.retriever.retrieve(question)

        selected_tables = [
            item["table"]
            for item in retrieved
        ]

        # Step 2: Apply business rules
        rule_result = self.rule_engine.apply_rules(
            question,
            selected_tables
        )

        if not rule_result["required_tables"]:

            raise ValueError(
                "No relevant database tables found."
            )

        # Step 3: Resolve table relationships
        resolved = self.resolver.resolve(
            rule_result["required_tables"]
        )

        if resolved["unresolved_pairs"]:

            raise ValueError(
                "Unable to resolve required table relationships."
            )

        # Step 4: Collect relevant table metadata
        tables = {}

        for table_name in resolved["resolved_tables"]:

            tables[table_name] = (
                self.catalogue["tables"][table_name]
            )

        # Step 5: Build structured context
        context = {
            "question": question,
            "database_type": "PostgreSQL",
            "schema": self.catalogue["schema"],
            "tables": tables,
            "relationships": resolved["relationships"],
            "business_rules": rule_result["matched_rules"],
            "business_instructions": rule_result["instructions"]
        }

        return context

    def build_prompt(self, question):

        context = self.build_context(question)

        sections = []

        sections.append(
            "You are a PostgreSQL Text-to-SQL assistant."
        )

        sections.append(
            "Generate a SQL query using only the "
            "provided database metadata."
        )

        sections.append("\nDATABASE TYPE: PostgreSQL")

        sections.append(
            f"\nDATABASE SCHEMA: {context['schema']}"
        )

        sections.append("\nAVAILABLE TABLES:")

        for table_name, metadata in context["tables"].items():

            sections.append(
                f"\nTable: {context['schema']}.{table_name}"
            )

            for column in metadata["columns"]:

                sections.append(
                    f"  - {column['column']} "
                    f"({column['data_type']})"
                )

            primary_keys = metadata["primary_keys"]

            sections.append(
                "  Primary keys: "
                + ", ".join(primary_keys)
            )

        sections.append("\nFOREIGN KEY RELATIONSHIPS:")

        for relationship in context["relationships"]:

            sections.append(
                f"- {relationship['source_table']}."
                f"{relationship['source_column']} -> "
                f"{relationship['target_table']}."
                f"{relationship['target_column']}"
            )

        sections.append("\nBUSINESS INSTRUCTIONS:")

        for instruction in context["business_instructions"]:

            sections.append(f"- {instruction}")

        sections.append("""
SQL GENERATION RULES:

1. Generate only one read-only SQL query.
2. Use SELECT statements or read-only CTEs.
3. Never generate INSERT, UPDATE, DELETE or DDL.
4. Use only the provided tables and columns.
5. Use schema-qualified table names.
6. Follow the provided foreign key relationships.
7. Follow the applicable business instructions.
8. Return only SQL without markdown or explanation.
9. If the question cannot be answered using the
   available metadata, return CANNOT_ANSWER.
""")

        sections.append(
            f"\nUSER QUESTION:\n{context['question']}"
        )

        return "\n".join(sections)


if __name__ == "__main__":

    builder = ContextBuilder()

    print("QueryMind Enterprise - Context Builder")

    while True:

        question = input("\nEnter your question: ")

        if question.strip().lower() == "exit":
            break

        try:

            context = builder.build_context(question)

            prompt = builder.build_prompt(question)

            print("\nSelected Tables:")

            for table in context["tables"]:

                print("-", table)

            print("\nTotal Tables:", len(context["tables"]))

            print("\nGenerated Prompt:")

            print("-" * 60)

            print(prompt)

            print("-" * 60)

            print("\nPrompt Characters:", len(prompt))

        except ValueError as error:

            print("Error:", error)
