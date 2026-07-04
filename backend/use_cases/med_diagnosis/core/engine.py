from __future__ import annotations
import os
import re
import json
import sqlite3
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any

from use_cases.med_diagnosis.core.llm import chat_completion

DB_PATH = os.getenv("MED_DB_PATH", str(Path(__file__).parents[1] / "data" / "med.db"))
HARVESTED_PATH = str(Path(__file__).parents[1] / "data" / "harvested.json")
META_PATH = str(Path(__file__).parents[1] / "data" / "med_metadata.yaml")

SQL_SYSTEM_PROMPT = """You are a SQL expert for a clinical SQLite database.
Rules:
- Write SQLite-compatible SELECT statements only. No INSERT/UPDATE/DELETE/DROP/CREATE.
- Always add LIMIT {max_rows} unless the query uses COUNT(*).
- For "how many" questions use SELECT COUNT(*).
- Resolve abbreviations: HbA1c=glycated hemoglobin (test_name='HbA1c'), T2DM=Type 2 diabetes, HTN=hypertension, CKD=chronic kidney disease.
- Use LOWER() for case-insensitive string matching.
- Use exact enum values shown in [enum: ...] metadata.
- Return ONLY the SQL query, no explanation, no markdown fences."""

SYNTHESIS_PROMPT = """You are a clinical data analyst. Answer the user's question using only the SQL query results provided.
Be concise, factual, and clinically precise. Do not invent data not in the results.
If results are empty, say no matching records were found."""

CYPHER_SYSTEM_PROMPT = """You are a Neo4j Cypher expert for a clinical knowledge graph.
Rules:
- Write read-only MATCH queries only. No CREATE/MERGE/DELETE/SET.
- Always add LIMIT {max_rows}.
- Return ONLY the Cypher query, no explanation."""

_harvested_cache: dict | None = None


def _load_harvested() -> dict:
    global _harvested_cache
    if _harvested_cache is None:
        try:
            with open(HARVESTED_PATH) as f:
                _harvested_cache = json.load(f)
        except Exception:
            _harvested_cache = {"tables": [], "columns": [], "business_terms": [], "join_edges": []}
    return _harvested_cache


@dataclass
class RetrievalTrace:
    tables: list[str] = field(default_factory=list)
    columns: list[dict] = field(default_factory=list)
    glossary: list[dict] = field(default_factory=list)
    join_edges: list[dict] = field(default_factory=list)
    bundle_text: str = ""
    subgraph: dict = field(default_factory=dict)
    chunks_selected: int = 0
    tokens_used: int = 0
    stage_meta: dict = field(default_factory=dict)
    pattern: str = "vector_only"


def _build_schema_context(trace: RetrievalTrace) -> str:
    h = _load_harvested()
    col_map: dict[str, list] = {}
    for c in h.get("columns", []):
        col_map.setdefault(c["tableName"], []).append(c)

    lines = ["# SCHEMA CONTEXT (from 11-stage retrieval)"]
    for tname in trace.tables:
        tbl = next((t for t in h.get("tables", []) if t["tableName"] == tname), None)
        desc = tbl["description"] if tbl else ""
        lines.append(f"\nTable: {tname} — {desc}")
        for col in col_map.get(tname, []):
            enum_str = f" [enum: {', '.join(col['enumValues'])}]" if col.get("enumValues") else ""
            lines.append(f"  - {col['columnName']} ({col['dataType']}): {col['description']}{enum_str}")

    if trace.join_edges:
        lines.append("\n# RELATIONSHIPS / JOIN EDGES")
        for je in trace.join_edges:
            lines.append(f"  {je['from_table']}.{je['from_col']} -> {je['to_table']}.{je['to_col']}")

    if trace.glossary:
        lines.append("\n# GLOSSARY")
        for g in trace.glossary:
            lines.append(f"  {g['term']}: {g.get('definition', g.get('fullName',''))}")

    return "\n".join(lines)


def _infer_tables_from_question(question: str) -> list[str]:
    q = question.lower()
    tables = []
    mapping = {
        "patient": ["patient", "patients", "pt", "person"],
        "lab_result": ["lab", "hba1c", "glucose", "creatinine", "egfr", "hemoglobin", "wbc", "ldl", "tsh", "test", "result"],
        "diagnosis": ["diagnos", "icd", "condition", "disease", "diabetes", "hypertension", "ckd"],
        "medication": ["medication", "med", "drug", "prescription", "metformin", "insulin", "statin"],
        "encounter": ["encounter", "visit", "admission", "appointment"],
        "vital_sign": ["vital", "blood pressure", "bp", "heart rate", "temperature", "weight"],
        "symptom": ["symptom", "complaint", "fatigue", "pain", "nausea"],
        "provider": ["provider", "doctor", "physician", "specialist"],
    }
    for tbl, keywords in mapping.items():
        if any(kw in q for kw in keywords):
            tables.append(tbl)
    if not tables:
        tables = ["patient"]
    return list(dict.fromkeys(tables))


def enrich_trace_from_harvested(trace: RetrievalTrace, question: str):
    h = _load_harvested()
    if not trace.tables:
        trace.tables = _infer_tables_from_question(question)
    # Add join edges for selected tables
    for je in h.get("join_edges", []):
        if je["from_table"] in trace.tables or je["to_table"] in trace.tables:
            if je not in trace.join_edges:
                trace.join_edges.append(je)
                for t in [je["from_table"], je["to_table"]]:
                    if t not in trace.tables:
                        trace.tables.append(t)
    # Add glossary terms
    q_lower = question.lower()
    for bt in h.get("business_terms", []):
        term_lower = bt["term"].lower()
        aliases = [a.lower() for a in bt.get("aliases", [])]
        if term_lower in q_lower or any(a in q_lower for a in aliases):
            if bt not in trace.glossary:
                trace.glossary.append(bt)


def payload_to_trace(platform_payload: dict, question: str = "") -> RetrievalTrace:
    trace = RetrievalTrace(
        bundle_text=platform_payload.get("bundle_text", ""),
        subgraph=platform_payload.get("subgraph", {}),
        chunks_selected=platform_payload.get("pruning_diagnostics", {}).get("chunks_selected", 0),
        tokens_used=platform_payload.get("pruning_diagnostics", {}).get("tokens_used", 0),
        stage_meta=platform_payload.get("stage_meta", {}),
        pattern="hybrid_graph_anchor",
    )
    # Extract tables from bundle chunks
    for chunk in platform_payload.get("bundle_chunks", []):
        meta = chunk.get("metadata", {})
        tbl = meta.get("tableName")
        if tbl and tbl not in trace.tables:
            trace.tables.append(tbl)
    enrich_trace_from_harvested(trace, question)
    return trace


def _generate_sql(question: str, trace: RetrievalTrace, max_rows: int = 100) -> str:
    schema_ctx = _build_schema_context(trace)
    prompt = SQL_SYSTEM_PROMPT.replace("{max_rows}", str(max_rows))
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"{schema_ctx}\n\nQuestion: {question}"},
    ]
    sql = chat_completion(messages)
    # Strip markdown fences if present
    sql = re.sub(r"```sql\s*", "", sql, flags=re.I)
    sql = re.sub(r"```\s*", "", sql)
    return sql.strip()


def _validate_sql(sql: str) -> tuple[bool, str]:
    upper = sql.upper().strip()
    if not upper.startswith("SELECT"):
        return False, "Only SELECT statements allowed"
    for kw in ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE"]:
        if re.search(rf"\b{kw}\b", upper):
            return False, f"Forbidden keyword: {kw}"
    return True, ""


def _execute_sql(sql: str, max_rows: int = 100) -> tuple[list[dict], str]:
    valid, err = _validate_sql(sql)
    if not valid:
        return [], err
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.execute(sql)
        rows = [dict(r) for r in cur.fetchmany(max_rows)]
        conn.close()
        return rows, ""
    except sqlite3.Error as e:
        return [], str(e)


def _repair_sql(sql: str, error: str, question: str, trace: RetrievalTrace, max_rows: int) -> str:
    schema_ctx = _build_schema_context(trace)
    messages = [
        {"role": "system", "content": SQL_SYSTEM_PROMPT.replace("{max_rows}", str(max_rows))},
        {"role": "user", "content": f"{schema_ctx}\n\nQuestion: {question}"},
        {"role": "assistant", "content": sql},
        {"role": "user", "content": f"That SQL failed with error: {error}\nPlease fix it and return only the corrected SQL."},
    ]
    fixed = chat_completion(messages)
    fixed = re.sub(r"```sql\s*", "", fixed, flags=re.I)
    fixed = re.sub(r"```\s*", "", fixed)
    return fixed.strip()


def _generate_cypher(question: str, trace: RetrievalTrace, max_rows: int = 50) -> str:
    prompt = CYPHER_SYSTEM_PROMPT.replace("{max_rows}", str(max_rows))
    context = trace.bundle_text[:3000] if trace.bundle_text else "Clinical knowledge graph with Patient, Diagnosis, LabResult, Medication nodes."
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"Graph context:\n{context}\n\nQuestion: {question}"},
    ]
    cypher = chat_completion(messages)
    cypher = re.sub(r"```cypher\s*", "", cypher, flags=re.I)
    cypher = re.sub(r"```\s*", "", cypher)
    return cypher.strip()


def _execute_cypher(cypher: str, driver, max_rows: int = 50) -> tuple[list[dict], str]:
    upper = cypher.upper().strip()
    if not upper.startswith("MATCH") and not upper.startswith("CALL"):
        return [], "Only MATCH/CALL queries allowed"
    for kw in ["CREATE", "MERGE", "DELETE", "SET", "REMOVE"]:
        if re.search(rf"\b{kw}\b", upper):
            return [], f"Forbidden keyword: {kw}"
    try:
        with driver.session() as s:
            result = s.run(cypher)
            rows = [dict(r) for r in result.fetch(max_rows)]
        return rows, ""
    except Exception as e:
        return [], str(e)


def synthesize_answer(question: str, sql: str, rows: list[dict]) -> str:
    if not rows and not sql:
        return "I could not find relevant clinical data for your question."
    rows_text = json.dumps(rows[:20], default=str) if rows else "No rows returned."
    messages = [
        {"role": "system", "content": SYNTHESIS_PROMPT},
        {"role": "user", "content": f"Question: {question}\nSQL: {sql}\nResults: {rows_text}"},
    ]
    return chat_completion(messages)


def generate_follow_ups(question: str, answer: str) -> list[str]:
    messages = [
        {"role": "system", "content": "Generate 3 short follow-up questions a clinician might ask next, based on the question and answer. Return as a JSON array of strings only."},
        {"role": "user", "content": f"Q: {question}\nA: {answer}"},
    ]
    raw = chat_completion(messages)
    try:
        raw = re.sub(r"```json\s*|```\s*", "", raw)
        return json.loads(raw)[:3]
    except Exception:
        return ["Show me more details", "Filter by date range", "Compare with other patients"]


def run_vector_only(question: str, neo4j_target: str = "backup", max_rows: int = 100) -> dict:
    """Basic mode: vector-only retrieval, no 11-stage pipeline."""
    from use_cases.med_diagnosis.core.neo4j import get_driver
    from context_engine.substrates.embedder import Embedder
    from context_engine.substrates.neo4j_substrate import Neo4jSubstrate

    driver = get_driver(neo4j_target)
    trace = RetrievalTrace(pattern="vector_only")
    bundle_text = ""

    if driver:
        substrate = Neo4jSubstrate(driver)
        embedder = Embedder()
        emb = embedder.embed(question)
        hits = substrate.vector_search("med_entity_emb", emb, k=20)
        for h in hits:
            meta = h.get("metadata", {})
            labels = meta.get("labels", [])
            for lbl in labels:
                if lbl in ("Table",) and meta.get("tableName") and meta["tableName"] not in trace.tables:
                    trace.tables.append(meta["tableName"])
        bundle_text = "\n---\n".join(h.get("text", "") for h in hits[:10])
        trace.bundle_text = bundle_text
        trace.chunks_selected = len(hits)

    enrich_trace_from_harvested(trace, question)
    sql = _generate_sql(question, trace, max_rows)
    rows, sql_err = _execute_sql(sql, max_rows)
    if sql_err and rows == []:
        sql = _repair_sql(sql, sql_err, question, trace, max_rows)
        rows, sql_err = _execute_sql(sql, max_rows)

    answer = synthesize_answer(question, sql, rows)
    follow_ups = generate_follow_ups(question, answer)

    return {
        "answer_text": answer,
        "generated_sql": sql,
        "sql_error": sql_err,
        "rows": rows,
        "follow_up_questions": follow_ups,
        "pattern": "vector_only",
        "platform": {"bundle_text": bundle_text, "subgraph": {"nodes": [], "relationships": []},
                     "stage_meta": {}, "pruning_diagnostics": {"chunks_selected": trace.chunks_selected}},
    }


def run_hybrid(question: str, platform_payload: dict, max_rows: int = 100) -> dict:
    """Optimized mode: uses 11-stage platform payload for SQL generation."""
    trace = payload_to_trace(platform_payload, question)
    sql = _generate_sql(question, trace, max_rows)
    rows, sql_err = _execute_sql(sql, max_rows)
    if sql_err and rows == []:
        sql = _repair_sql(sql, sql_err, question, trace, max_rows)
        rows, sql_err = _execute_sql(sql, max_rows)

    answer = synthesize_answer(question, sql, rows)
    follow_ups = generate_follow_ups(question, answer)

    return {
        "answer_text": answer,
        "generated_sql": sql,
        "sql_error": sql_err,
        "rows": rows,
        "follow_up_questions": follow_ups,
        "pattern": "hybrid_graph_anchor",
        "platform": platform_payload,
    }


def run_cypher_mode(question: str, platform_payload: dict, neo4j_target: str = "primary", max_rows: int = 50) -> dict:
    """Cypher mode: generates and executes Cypher against primary Neo4j."""
    from use_cases.med_diagnosis.core.neo4j import get_driver
    trace = payload_to_trace(platform_payload, question)
    cypher = _generate_cypher(question, trace, max_rows)
    driver = get_driver(neo4j_target)
    rows, cypher_err = [], "Neo4j not available"
    if driver:
        rows, cypher_err = _execute_cypher(cypher, driver, max_rows)
        if cypher_err and not rows:
            # Retry with simpler query
            cypher = _generate_cypher(f"Simple version: {question}", trace, max_rows)
            rows, cypher_err = _execute_cypher(cypher, driver, max_rows)

    answer = synthesize_answer(question, cypher, rows)
    follow_ups = generate_follow_ups(question, answer)

    return {
        "answer_text": answer,
        "generated_cypher": cypher,
        "cypher_error": cypher_err,
        "rows": rows,
        "follow_up_questions": follow_ups,
        "pattern": "text2cypher",
        "platform": platform_payload,
    }
