"""Stage 9: BVCS Scoring"""
from __future__ import annotations
import time
import math
from datetime import datetime, timezone
from context_engine.core.models import PipelineContext, ScoredChunk

CLINICAL_CRITICALITY_KEYS = {"abnormal_flag", "severity", "certainty", "critical", "alert"}
W_A, W_B, W_C = 0.6, 0.3, 0.1


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb + 1e-9)


def _jaccard(a: str, b: str) -> float:
    sa, sb = set(a.lower().split()), set(b.lower().split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def _recency_score(metadata: dict) -> float:
    ts = metadata.get("pipeline_ts") or metadata.get("result_date") or metadata.get("encounter_date")
    if not ts:
        return 0.5
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        days = (now - dt).days
        return math.exp(-days / 365.0)
    except Exception:
        return 0.5


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    query_emb = ctx.query_embedding
    query_text = ctx.query

    scored: list[ScoredChunk] = []
    for chunk in ctx.enriched_chunks:
        # Axis A: semantic relevance
        if query_emb and chunk.embedding:
            axis_a = _cosine(query_emb, chunk.embedding)
        else:
            axis_a = _jaccard(query_text, chunk.text)
        boost = chunk.metadata.get("boost_axis_a", 0.0)
        axis_a = min(1.0, axis_a + boost)

        # Axis B: task criticality
        axis_b = 0.0
        for key in CLINICAL_CRITICALITY_KEYS:
            if key in chunk.metadata and chunk.metadata[key]:
                axis_b = min(1.0, axis_b + 0.2)
        for word in query_text.lower().split():
            if word in chunk.text.lower():
                axis_b = min(1.0, axis_b + 0.05)

        # Axis C: recency
        axis_c = _recency_score(chunk.metadata)

        score = W_A * axis_a + W_B * axis_b + W_C * axis_c
        scored.append(ScoredChunk(chunk=chunk, score=score, axis_a=axis_a, axis_b=axis_b, axis_c=axis_c))

    ctx.ranked_chunks = sorted(scored, key=lambda x: x.score, reverse=True)
    ctx.stage_meta["scoring"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "ranked": len(ctx.ranked_chunks),
    }
    return ctx
