
import json
import re

from pathlib import Path

from schema.schema_retriever import SchemaRetriever
from schema.relationship_resolver import RelationshipResolver


BASE_DIR = Path(__file__).resolve().parent.parent


class BusinessRuleEngine:

    def __init__(self):

        self.rules = self.load_rules()

    def load_rules(self):

        file_path = (
            BASE_DIR / "config" / "business_rules.json"
        )

        with open(file_path, "r", encoding="utf-8") as file:

            return json.load(file)

    def normalize_text(self, text):

        text = text.lower()

        text = re.sub(r"[^a-z0-9\s]", " ", text)

        return " ".join(text.split())

    def match_rules(self, question):

        question = self.normalize_text(question)

        matched_rules = []

        for rule in self.rules:

            for keyword in rule["keywords"]:

                normalized_keyword = self.normalize_text(
                    keyword
                )

                pattern = (
                    r"\b"
                    + re.escape(normalized_keyword)
                    + r"\b"
                )

                if re.search(pattern, question):

                    matched_rules.append(rule)

                    break

        # Explicit access scope takes precedence
        # over general effective-access rules.

        matched_ids = {
            rule["rule_id"]
            for rule in matched_rules
        }

        if "IAM_002" in matched_ids or "IAM_003" in matched_ids:

            matched_rules = [
                rule for rule in matched_rules
                if rule["rule_id"] != "IAM_001"
            ]

        return matched_rules

    def apply_rules(self, question, selected_tables):

        matched_rules = self.match_rules(question)

        required_tables = set(selected_tables)

        instructions = []

        for rule in matched_rules:

            required_tables.update(
                rule["required_tables"]
            )

            instructions.extend(
                rule["instructions"]
            )

        return {
            "matched_rules": [
                {
                    "rule_id": rule["rule_id"],
                    "name": rule["name"]
                }
                for rule in matched_rules
            ],
            "required_tables": sorted(required_tables),
            "instructions": list(
                dict.fromkeys(instructions)
            )
        }


if __name__ == "__main__":

    retriever = SchemaRetriever()

    resolver = RelationshipResolver()

    rule_engine = BusinessRuleEngine()

    print("QueryMind Enterprise - Business Rule Engine")

    while True:

        question = input("\nEnter your question: ")

        if question.strip().lower() == "exit":
            break

        retrieved = retriever.retrieve(question)

        selected_tables = [
            item["table"] for item in retrieved
        ]

        result = rule_engine.apply_rules(
            question,
            selected_tables
        )

        if not result["required_tables"]:

            print("No relevant tables or rules found.")

            continue

        resolved = resolver.resolve(
            result["required_tables"]
        )

        print("\nRetrieved Tables:")

        print(selected_tables)

        print("\nMatched Business Rules:")

        for rule in result["matched_rules"]:

            print(
                rule["rule_id"],
                "-",
                rule["name"]
            )

        print("\nFinal Tables:")

        for table in resolved["resolved_tables"]:

            print("-", table)

        print("\nBusiness Instructions:")

        for instruction in result["instructions"]:

            print("-", instruction)

        if resolved["unresolved_pairs"]:

            print("\nUnresolved Relationships:")

            print(resolved["unresolved_pairs"])
