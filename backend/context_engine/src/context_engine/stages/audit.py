"""Stage 8: Audit"""
from __future__ import annotations
import time
from context_engine.core.models import PipelineContext


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    ctx.stage_meta["audit"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "query": ctx.query,
        "variants_count": len(ctx.query_variants),
        "seed_ids_count": len(ctx.seed_node_ids),
        "chunk_ids_count": len(ctx.enriched_chunks),
        "subgraph_nodes": len(ctx.subgraph.nodes),
        "subgraph_rels": len(ctx.subgraph.relationships),
        "session_id": ctx.session_id,
        "run_id": ctx.run_id,
    }
    return ctx
