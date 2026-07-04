"""Stage 11: Synthesis"""
from __future__ import annotations
import time
from context_engine.core.models import PipelineContext


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    parts = [sc.chunk.text for sc in ctx.pruned_chunks]
    ctx.synthesized_context = "\n---\n".join(parts)
    ctx.stage_meta["synthesis"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "length": len(ctx.synthesized_context),
    }
    return ctx
