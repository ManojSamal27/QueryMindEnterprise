
import re

from schema.catalogue_loader import (
    load_schema_catalogue,
    load_business_glossary
)


class SchemaRetriever:

    def __init__(self):

        self.catalogue = load_schema_catalogue()

        self.glossary = load_business_glossary()

    def normalize_text(self, text):

        text = text.lower()

        text = re.sub(r"[^a-z0-9\s]", " ", text)

        return " ".join(text.split())

    def retrieve(self, question, top_k=5):

        question = self.normalize_text(question)

        results = []

        for table_name, metadata in self.glossary.items():

            if table_name not in self.catalogue["tables"]:
                continue

            score = 0

            matched_keywords = []

            for keyword in metadata["keywords"]:

                normalized_keyword = self.normalize_text(
                    keyword
                )

                pattern = (
                    r"\b"
                    + re.escape(normalized_keyword)
                    + r"\b"
                )

                if re.search(pattern, question):

                    keyword_score = len(
                        normalized_keyword.split()
                    )

                    score += keyword_score

                    matched_keywords.append(keyword)

            if score > 0:

                results.append({
                    "table": table_name,
                    "score": score,
                    "matched_keywords": matched_keywords
                })

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return results[:top_k]


if __name__ == "__main__":

    retriever = SchemaRetriever()

    print("QueryMind Enterprise - Schema Retriever")
    print("Type exit to stop.")

    while True:

        question = input("\nEnter your question: ")

        if question.strip().lower() == "exit":
            break

        results = retriever.retrieve(question)

        if not results:

            print("No relevant tables found.")

            continue

        print("\nRelevant tables:")

        for result in results:

            print(
                f"\nTable: {result['table']}"
            )

            print(
                f"Score: {result['score']}"
            )

            print(
                f"Matched keywords: "
                f"{result['matched_keywords']}"
            )
