"""
load.py - Loads harvested.json into Neo4j, creates vector + fulltext indexes
Run: python load.py [--reseed]
"""
import json
import os
import sys
from pathlib import Path

HARVESTED_PATH = os.path.join(os.path.dirname(__file__), "../data/harvested.json")
SEED_BATCH_ID = os.getenv("MED_SEED_BATCH_ID", "med_demo_v1")
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
BACKUP_URI = os.getenv("NEO4J_BACKUP_URI", NEO4J_URI)
BACKUP_USER = os.getenv("NEO4J_BACKUP_USER", NEO4J_USER)
BACKUP_PASSWORD = os.getenv("NEO4J_BACKUP_PASSWORD", NEO4J_PASSWORD)
DIM = 1536


def get_embedder():
    sys.path.insert(0, str(Path(__file__).parents[4] / "context_engine" / "src"))
    from context_engine.substrates.embedder import Embedder
    return Embedder()


def load_to_neo4j(driver, data: dict, embedder):
    with driver.session() as session:
        if "--reseed" in sys.argv:
            session.run("MATCH (n:Entity) WHERE n.seed_batch_id=$bid DETACH DELETE n", bid=SEED_BATCH_ID)
            print("Cleared existing nodes.")

        # Tables
        for t in data.get("tables", []):
            text = f"{t['tableName']}: {t['description']}"
            emb = embedder.embed(text)
            session.run(
                "MERGE (n:Table:Entity {tableName: $name, seed_batch_id: $bid}) "
                "SET n.description=$desc, n.schemaName=$schema, n.embedding=$emb",
                name=t["tableName"], bid=SEED_BATCH_ID,
                desc=t["description"], schema=t.get("schemaName","main"), emb=emb
            )

        # Columns
        for c in data.get("columns", []):
            text = f"{c['columnName']} ({c['tableName']}): {c['description']}"
            emb = embedder.embed(text)
            session.run(
                "MERGE (n:Column:Entity {columnName: $col, tableName: $tbl, seed_batch_id: $bid}) "
                "SET n.description=$desc, n.dataType=$dtype, n.enumValues=$enums, n.embedding=$emb",
                col=c["columnName"], tbl=c["tableName"], bid=SEED_BATCH_ID,
                desc=c["description"], dtype=c.get("dataType","TEXT"),
                enums=c.get("enumValues",[]), emb=emb
            )
            # HAS_COLUMN relationship
            session.run(
                "MATCH (t:Table {tableName:$tbl, seed_batch_id:$bid}) "
                "MATCH (c:Column {columnName:$col, tableName:$tbl, seed_batch_id:$bid}) "
                "MERGE (t)-[:HAS_COLUMN]->(c)",
                tbl=c["tableName"], col=c["columnName"], bid=SEED_BATCH_ID
            )

        # Business Terms
        for bt in data.get("business_terms", []):
            text = f"{bt['term']}: {bt['definition']}"
            emb = embedder.embed(text)
            session.run(
                "MERGE (n:BusinessTerm:Entity {term: $term, seed_batch_id: $bid}) "
                "SET n.fullName=$fn, n.definition=$def, n.aliases=$aliases, n.embedding=$emb",
                term=bt["term"], bid=SEED_BATCH_ID,
                fn=bt.get("fullName",""), definition=bt.get("definition",""),
                aliases=bt.get("aliases",[]), emb=emb
            )

        # Join edges
        for je in data.get("join_edges", []):
            session.run(
                "MATCH (a:Table {tableName:$from_t, seed_batch_id:$bid}) "
                "MATCH (b:Table {tableName:$to_t, seed_batch_id:$bid}) "
                "MERGE (a)-[:JOINS {fromCol:$fc, toCol:$tc}]->(b)",
                from_t=je["from_table"], to_t=je["to_table"],
                fc=je["from_col"], tc=je["to_col"], bid=SEED_BATCH_ID
            )

        print(f"Loaded {len(data.get('tables',[]))} tables, {len(data.get('columns',[]))} columns, "
              f"{len(data.get('business_terms',[]))} terms.")

        # Create vector indexes
        indexes = [
            ("med_entity_emb", "Entity"),
            ("med_table_emb", "Table"),
            ("med_column_emb", "Column"),
            ("med_businessterm_emb", "BusinessTerm"),
        ]
        for idx_name, label in indexes:
            try:
                session.run(
                    f"CREATE VECTOR INDEX {idx_name} IF NOT EXISTS "
                    f"FOR (n:{label}) ON (n.embedding) "
                    f"OPTIONS {{indexConfig: {{`vector.dimensions`: {DIM}, `vector.similarity_function`: 'cosine'}}}}"
                )
                print(f"Created vector index: {idx_name}")
            except Exception as e:
                print(f"Index {idx_name}: {e}")

        # Fulltext index
        try:
            session.run(
                "CREATE FULLTEXT INDEX med_entity_text_idx IF NOT EXISTS "
                "FOR (n:Entity) ON EACH [n.description, n.definition, n.term, n.columnName, n.tableName]"
            )
            print("Created fulltext index: med_entity_text_idx")
        except Exception as e:
            print(f"Fulltext index: {e}")


def main():
    try:
        from neo4j import GraphDatabase
    except ImportError:
        print("neo4j driver not installed. Run: pip install neo4j")
        return

    with open(HARVESTED_PATH) as f:
        data = json.load(f)

    embedder = get_embedder()

    for label, uri, user, pwd in [
        ("PRIMARY", NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD),
        ("BACKUP",  BACKUP_URI, BACKUP_USER, BACKUP_PASSWORD),
    ]:
        if uri == NEO4J_URI and label == "BACKUP" and BACKUP_URI == NEO4J_URI:
            print("Backup URI same as primary, skipping duplicate load.")
            continue
        print(f"\nLoading into {label} Neo4j: {uri}")
        try:
            driver = GraphDatabase.driver(uri, auth=(user, pwd))
            driver.verify_connectivity()
            load_to_neo4j(driver, data, embedder)
            driver.close()
        except Exception as e:
            print(f"Failed to connect to {label} Neo4j: {e}")


if __name__ == "__main__":
    main()
