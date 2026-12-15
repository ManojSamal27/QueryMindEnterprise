
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_DIR = BASE_DIR / "config"


def load_schema_catalogue():

    file_path = CONFIG_DIR / "schema_catalogue.json"

    with open(file_path, "r", encoding="utf-8") as file:
        catalogue = json.load(file)

    if not catalogue.get("tables"):
        raise ValueError("Schema catalogue contains no tables")

    return catalogue


def load_business_glossary():

    file_path = CONFIG_DIR / "business_glossary.json"

    with open(file_path, "r", encoding="utf-8") as file:
        glossary = json.load(file)

    return glossary


if __name__ == "__main__":

    catalogue = load_schema_catalogue()

    glossary = load_business_glossary()

    print("Schema catalogue loaded successfully!")

    print("Tables:", len(catalogue["tables"]))

    print("Relationships:", len(catalogue["relationships"]))

    print("Business glossary loaded successfully!")

    print("Glossary entries:", len(glossary))

    missing_tables = set(glossary) - set(catalogue["tables"])

    if missing_tables:
        raise ValueError(
            f"Unknown glossary tables: {missing_tables}"
        )

    print("Glossary validation successful!")
