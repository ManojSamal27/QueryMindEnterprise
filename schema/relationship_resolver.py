
from collections import defaultdict, deque
from itertools import combinations

from schema.catalogue_loader import load_schema_catalogue
from schema.schema_retriever import SchemaRetriever


class RelationshipResolver:

    def __init__(self):

        self.catalogue = load_schema_catalogue()
        self.relationships = self.catalogue["relationships"]
        self.graph = defaultdict(set)

        self.build_graph()

    def build_graph(self):

        for relationship in self.relationships:

            source = relationship["source_table"]
            target = relationship["target_table"]

            if relationship.get("target_schema") != self.catalogue["schema"]:
                continue

            self.graph[source].add(target)
            self.graph[target].add(source)

    def find_shortest_path(
        self,
        source,
        target,
        allowed_tables=None
    ):

        queue = deque([(source, [source])])
        visited = {source}

        while queue:

            current_table, path = queue.popleft()

            if current_table == target:
                return path

            for neighbour in sorted(self.graph[current_table]):

                # Restrict traversal to selected tables
                if allowed_tables is not None:

                    if neighbour not in allowed_tables:
                        continue

                if neighbour not in visited:

                    visited.add(neighbour)

                    queue.append(
                        (neighbour, path + [neighbour])
                    )

        return None

    def resolve(self, selected_tables):

        selected_tables = list(dict.fromkeys(selected_tables))

        unknown_tables = (
            set(selected_tables)
            - set(self.catalogue["tables"])
        )

        if unknown_tables:

            raise ValueError(
                f"Unknown tables: {unknown_tables}"
            )

        resolved_tables = set(selected_tables)

        join_paths = []
        unresolved_pairs = []

        for source, target in combinations(selected_tables, 2):

            # First preference:
            # Search within already resolved tables

            path = self.find_shortest_path(
                source,
                target,
                allowed_tables=resolved_tables
            )

            # Fallback:
            # Search the complete database graph

            if path is None:

                path = self.find_shortest_path(
                    source,
                    target
                )

            if path:

                resolved_tables.update(path)
                join_paths.append(path)

            else:

                unresolved_pairs.append(
                    [source, target]
                )

        relevant_relationships = [

            relationship

            for relationship in self.relationships

            if relationship["source_table"] in resolved_tables

            and relationship["target_table"] in resolved_tables

            and relationship.get("target_schema")
            == self.catalogue["schema"]
        ]

        return {

            "selected_tables": selected_tables,

            "resolved_tables": sorted(resolved_tables),

            "intermediate_tables": sorted(
                resolved_tables - set(selected_tables)
            ),

            "join_paths": join_paths,

            "relationships": relevant_relationships,

            "unresolved_pairs": unresolved_pairs
        }


if __name__ == "__main__":

    retriever = SchemaRetriever()
    resolver = RelationshipResolver()

    print("QueryMind Enterprise - Relationship Resolver")

    while True:

        question = input("\nEnter your question: ")

        if question.strip().lower() == "exit":
            break

        retrieved = retriever.retrieve(question)

        selected_tables = [
            item["table"]
            for item in retrieved
        ]

        if not selected_tables:

            print("No relevant tables found.")
            continue

        result = resolver.resolve(selected_tables)

        print("\nSelected Tables:")
        print(result["selected_tables"])

        print("\nResolved Tables:")
        print(result["resolved_tables"])

        print("\nIntermediate Tables:")
        print(result["intermediate_tables"])

        print("\nJoin Paths:")

        for path in result["join_paths"]:

            print(" -> ".join(path))

        print("\nUnresolved Pairs:")
        print(result["unresolved_pairs"])
