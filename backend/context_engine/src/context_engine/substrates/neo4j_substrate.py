from __future__ import annotations
from typing import Any


class Neo4jSubstrate:
    def __init__(self, driver, database: str = "neo4j"):
        self.driver = driver
        self.database = database

    def _run(self, cypher: str, params: dict = None) -> list[dict]:
        with self.driver.session(database=self.database) as session:
            result = session.run(cypher, params or {})
            return [dict(r) for r in result]

    def vector_search(self, index_name: str, embedding: list[float], k: int = 20) -> list[dict]:
        cypher = (
            "CALL db.index.vector.queryNodes($index, $k, $emb) "
            "YIELD node, score "
            "RETURN elementId(node) AS id, "
            "coalesce(node.description, node.definition, node.term, node.columnName, node.tableName, '') AS text, "
            "score, labels(node) AS labels, properties(node) AS metadata"
        )
        try:
            rows = self._run(cypher, {"index": index_name, "k": k, "emb": embedding})
            return [{"id": r["id"], "text": r["text"], "score": r["score"],
                     "metadata": {**r.get("metadata", {}), "labels": r.get("labels", [])}} for r in rows]
        except Exception:
            return []

    def fulltext_search(self, index_name: str, query: str, k: int = 15) -> list[dict]:
        cypher = (
            "CALL db.index.fulltext.queryNodes($index, $query) "
            "YIELD node, score "
            "RETURN elementId(node) AS id, "
            "coalesce(node.description, node.definition, node.term, node.columnName, node.tableName, '') AS text, "
            "score, labels(node) AS labels"
        )
        try:
            rows = self._run(cypher, {"index": index_name, "query": query})
            return [{"id": r["id"], "text": r["text"], "score": r["score"],
                     "metadata": {"labels": r.get("labels", [])}} for r in rows[:k]]
        except Exception:
            return []

    def expand_subgraph(self, seed_ids: list[str], max_hops: int = 2,
                        max_nodes: int = 200, labels_allow: set = None,
                        rel_allow: set = None) -> dict:
        if not seed_ids:
            return {"nodes": [], "relationships": []}
        label_filter = ""
        if labels_allow:
            label_filter = "AND any(l IN labels(n) WHERE l IN $labels)"
        cypher = f"""
        MATCH (seed) WHERE elementId(seed) IN $seeds
        CALL apoc.path.subgraphAll(seed, {{maxLevel: $hops, limit: $max_nodes}})
        YIELD nodes, relationships
        UNWIND nodes AS n
        WITH n WHERE true {label_filter}
        RETURN collect(DISTINCT {{
            id: elementId(n), labels: labels(n), properties: properties(n)
        }}) AS nodes
        """
        # Fallback without APOC
        cypher_simple = """
        MATCH (seed) WHERE elementId(seed) IN $seeds
        OPTIONAL MATCH (seed)-[r*1..2]-(neighbor)
        RETURN collect(DISTINCT {id: elementId(seed), labels: labels(seed), properties: properties(seed)}) +
               collect(DISTINCT {id: elementId(neighbor), labels: labels(neighbor), properties: properties(neighbor)}) AS nodes
        """
        try:
            rows = self._run(cypher, {"seeds": seed_ids, "hops": max_hops,
                                       "max_nodes": max_nodes, "labels": list(labels_allow or [])})
            nodes = rows[0]["nodes"] if rows else []
        except Exception:
            try:
                rows = self._run(cypher_simple, {"seeds": seed_ids})
                nodes = rows[0]["nodes"] if rows else []
            except Exception:
                nodes = []

        # Get relationships
        rel_cypher = """
        MATCH (a)-[r]->(b)
        WHERE elementId(a) IN $ids AND elementId(b) IN $ids
        RETURN elementId(a) AS source, elementId(b) AS target, type(r) AS type, properties(r) AS props
        LIMIT 500
        """
        node_ids = [n["id"] for n in nodes if n and n.get("id")]
        rels = []
        if node_ids:
            try:
                rel_rows = self._run(rel_cypher, {"ids": node_ids})
                rels = [{"source": r["source"], "target": r["target"],
                         "type": r["type"], "properties": r.get("props", {})} for r in rel_rows]
            except Exception:
                pass

        return {"nodes": [n for n in nodes if n and n.get("id")], "relationships": rels}

    def run_cypher(self, cypher: str, params: dict = None) -> list[dict]:
        return self._run(cypher, params)

    def ping(self) -> bool:
        try:
            self._run("RETURN 1")
            return True
        except Exception:
            return False
