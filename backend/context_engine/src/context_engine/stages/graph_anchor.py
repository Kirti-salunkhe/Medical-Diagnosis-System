from __future__ import annotations
import time
import hashlib
from context_engine.core.models import PipelineContext, ContextChunk


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    graph = config.get("graph")
    profile = config.get("profile", {})
    engine_cfg = profile.get("engine", {}) if isinstance(profile, dict) else {}
    es_cfg = engine_cfg.get("entity_search", {})

    if not es_cfg.get("enabled", True) or graph is None:
        ctx.stage_meta["graph_anchor"] = {"elapsed_ms": 0, "anchored": 0, "skipped": True}
        return ctx

    index_name = es_cfg.get("index_name", "med_entity_text_idx")
    k = es_cfg.get("k", 15)
    boost = es_cfg.get("score_boost", 0.6)
    anchored = 0

    for variant, _ in ctx.query_variants[:2]:
        try:
            hits = graph.fulltext_search(index_name, variant, k)
        except Exception:
            hits = []
        for h in hits:
            cid = h.get("id") or hashlib.md5(h.get("text", "").encode()).hexdigest()[:12]
            existing_ids = {c.id for c in ctx.raw_chunks}
            if cid not in existing_ids:
                chunk = ContextChunk(
                    id=cid,
                    text=h.get("text", ""),
                    metadata={**h.get("metadata", {}), "seed_source": "graph_anchor", "boost_axis_a": boost},
                    score=h.get("score", 0.0),
                )
                ctx.raw_chunks.append(chunk)
                ctx.seed_node_ids.append(cid)
                anchored += 1
            else:
                for c in ctx.raw_chunks:
                    if c.id == cid:
                        c.metadata["boost_axis_a"] = boost

    ctx.stage_meta["graph_anchor"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "anchored_new": anchored,
        "total_seeds": len(ctx.seed_node_ids),
    }
    return ctx
