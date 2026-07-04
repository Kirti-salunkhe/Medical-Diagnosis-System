"""Stage 7: Enrichment"""
from __future__ import annotations
import time
from datetime import datetime, timezone
from context_engine.core.models import PipelineContext


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    ts = datetime.now(timezone.utc).isoformat()
    for chunk in ctx.raw_chunks:
        chunk.metadata.setdefault("source", "context_engine")
        chunk.metadata.setdefault("pipeline_ts", ts)
        chunk.metadata.setdefault("session_id", ctx.session_id)
    ctx.enriched_chunks = ctx.raw_chunks
    ctx.stage_meta["enrichment"] = {"elapsed_ms": round((time.time() - t0) * 1000, 2), "chunks": len(ctx.enriched_chunks)}
    return ctx
