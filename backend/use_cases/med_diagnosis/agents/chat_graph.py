from __future__ import annotations
import os
import uuid
import json
import asyncio
from typing import AsyncGenerator

from use_cases.med_diagnosis.core import engine, platform as platform_mod
from use_cases.med_diagnosis.core.neo4j import ping as neo4j_ping

SCOPE_KEYWORDS = [
    "patient", "diagnosis", "lab", "medication", "symptom", "encounter",
    "clinical", "icd", "hba1c", "glucose", "creatinine", "blood", "disease",
    "treatment", "prescription", "vital", "provider", "hospital", "medical",
    "diabetes", "hypertension", "kidney", "heart", "cancer", "drug", "dose",
    "how many", "list", "show", "find", "count", "average", "which",
]


def _is_in_scope(question: str) -> bool:
    q = question.lower()
    return any(kw in q for kw in SCOPE_KEYWORDS)


def _is_greeting(question: str) -> bool:
    import re
    return bool(re.match(r"^\s*(hi|hello|hey|greetings|good\s+(morning|afternoon|evening))\b", question, re.I))


async def stream_chat(
    question: str,
    mode: str,
    session_id: str,
    run_id: str,
    max_rows: int,
    neo4j_target: str,
    session_store,
) -> AsyncGenerator[str, None]:

    def sse(event: str, data: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

    # Stage: received
    yield sse("stage", {"name": "question_received", "elapsed_ms": 0})
    await asyncio.sleep(0)

    # Greeting check
    if _is_greeting(question):
        yield sse("result", {
            "ok": True,
            "answer_text": "Hello! I'm the Medical Diagnosis Assistant. Ask me about patients, diagnoses, lab results, medications, or clinical data.",
            "generated_sql": "", "rows": [], "follow_up_questions": [],
            "platform": {"subgraph": {"nodes": [], "relationships": []}, "stage_meta": {}},
            "mode": mode, "run_id": run_id,
        })
        return

    # Scope check
    if not _is_in_scope(question):
        yield sse("result", {
            "ok": False,
            "answer_text": "I can only answer questions about clinical data: patients, diagnoses, lab results, medications, and encounters. Please rephrase your question.",
            "generated_sql": "", "rows": [], "follow_up_questions": [],
            "platform": {"subgraph": {"nodes": [], "relationships": []}, "stage_meta": {}},
            "mode": mode, "run_id": run_id,
        })
        return

    # History rewrite stage
    history = session_store.get_history(session_id, limit=5)
    yield sse("stage", {"name": "question_rewritten", "elapsed_ms": 10, "rewrite_used_history": bool(history)})
    await asyncio.sleep(0)

    result: dict = {}

    if mode == "basic":
        yield sse("stage", {"name": "metadata_fetched", "elapsed_ms": 50, "pattern": "vector_only"})
        await asyncio.sleep(0)
        result = engine.run_vector_only(question, neo4j_target=neo4j_target, max_rows=max_rows)
        yield sse("stage", {"name": "sql_generated", "elapsed_ms": 200})
        await asyncio.sleep(0)
        yield sse("stage", {"name": "sql_executed", "elapsed_ms": 250, "rows": len(result.get("rows", []))})
        await asyncio.sleep(0)

    elif mode == "cypher":
        yield sse("stage", {"name": "metadata_fetched", "elapsed_ms": 50, "pattern": "hybrid_graph_anchor"})
        await asyncio.sleep(0)
        plat = platform_mod.query(
            question, mode="cypher", session_id=session_id, run_id=run_id,
            skip_query_rewrite=True, neo4j_target=neo4j_target,
        )
        yield sse("stage", {"name": "cypher_generated", "elapsed_ms": 300,
                             "chunks_selected": plat.get("pruning_diagnostics", {}).get("chunks_selected", 0)})
        await asyncio.sleep(0)
        result = engine.run_cypher_mode(question, plat, neo4j_target=neo4j_target, max_rows=max_rows)
        yield sse("stage", {"name": "cypher_executed", "elapsed_ms": 400, "rows": len(result.get("rows", []))})
        await asyncio.sleep(0)

    else:  # optimized
        yield sse("stage", {"name": "metadata_fetched", "elapsed_ms": 50, "pattern": "hybrid_graph_anchor"})
        await asyncio.sleep(0)
        plat = platform_mod.query(
            question, mode="optimized", session_id=session_id, run_id=run_id,
            skip_query_rewrite=True, neo4j_target=neo4j_target,
        )
        sm = plat.get("stage_meta", {})
        yield sse("stage", {
            "name": "metadata_fetched", "elapsed_ms": sm.get("retrieval", {}).get("elapsed_ms", 100),
            "chunks_selected": plat.get("pruning_diagnostics", {}).get("chunks_selected", 0),
            "subgraph_nodes": len(plat.get("subgraph", {}).get("nodes", [])),
            "pattern": "hybrid_graph_anchor",
        })
        await asyncio.sleep(0)
        result = engine.run_hybrid(question, plat, max_rows=max_rows)
        yield sse("stage", {"name": "sql_generated", "elapsed_ms": sm.get("scoring", {}).get("elapsed_ms", 200)})
        await asyncio.sleep(0)
        yield sse("stage", {"name": "sql_executed", "elapsed_ms": 300, "rows": len(result.get("rows", []))})
        await asyncio.sleep(0)

    yield sse("stage", {"name": "answer_synthesised", "elapsed_ms": 400})
    await asyncio.sleep(0)

    # Persist turn
    session_store.append_turn(
        session_id=session_id, run_id=run_id,
        question=question, answer=result.get("answer_text", ""),
        mode=mode, sql=result.get("generated_sql", "") or result.get("generated_cypher", ""),
        rows=result.get("rows", [])[:50],
        platform={
            "subgraph": result.get("platform", {}).get("subgraph", {}),
            "stage_meta": result.get("platform", {}).get("stage_meta", {}),
            "pruning_diagnostics": result.get("platform", {}).get("pruning_diagnostics", {}),
            "bundle_text": result.get("platform", {}).get("bundle_text", "")[:2000],
        },
    )

    yield sse("result", {
        "ok": True,
        "answer_text": result.get("answer_text", ""),
        "generated_sql": result.get("generated_sql", ""),
        "generated_cypher": result.get("generated_cypher", ""),
        "sql_error": result.get("sql_error", ""),
        "rows": result.get("rows", []),
        "follow_up_questions": result.get("follow_up_questions", []),
        "pattern": result.get("pattern", mode),
        "platform": result.get("platform", {}),
        "mode": mode,
        "run_id": run_id,
    })
