from __future__ import annotations
import time
import hashlib
from context_engine.core.models import PipelineContext, ContextChunk


def _rrf_fuse(ranked_lists: list[list[tuple[str, float]]], k: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, (doc_id, _) in enumerate(ranked):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    graph = config.get("graph")
    embedder = config.get("embedder")

    if ctx.intent.skip_retrieval or graph is None:
        ctx.stage_meta["retrieval"] = {"elapsed_ms": 0, "chunks": 0, "skipped": True}
        return ctx

    k = ctx.plan.k_vector
    index_name = ctx.routes.vector_index_name
    all_ranked: list[list[tuple[str, float]]] = []
    chunk_map: dict[str, ContextChunk] = {}

    for variant, weight in ctx.query_variants[:3]:
        try:
            emb = embedder.embed(variant) if embedder else None
            hits = graph.vector_search(index_name, emb, k) if emb else []
        except Exception:
            hits = []

        ranked: list[tuple[str, float]] = []
        for h in hits:
            cid = h.get("id") or hashlib.md5(h.get("text", "").encode()).hexdigest()[:12]
            chunk = ContextChunk(
                id=cid,
                text=h.get("text", ""),
                embedding=h.get("embedding"),
                metadata={**h.get("metadata", {}), "seed_source": "vector"},
                score=h.get("score", 0.0),
            )
            chunk_map[cid] = chunk
            ranked.append((cid, h.get("score", 0.0)))
        all_ranked.append(ranked)

    if ctx.query_variants:
        try:
            ctx.query_embedding = embedder.embed(ctx.query_variants[0][0]) if embedder else None
        except Exception:
            ctx.query_embedding = None

    fused = _rrf_fuse(all_ranked)
    for cid, score in fused:
        if cid in chunk_map:
            chunk_map[cid].score = score
            ctx.raw_chunks.append(chunk_map[cid])
            ctx.seed_node_ids.append(cid)

    ctx.stage_meta["retrieval"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "chunks": len(ctx.raw_chunks),
        "variants_used": len(ctx.query_variants),
    }
    return ctx
