"""Stage 12: Assembly"""
from __future__ import annotations
import time
from context_engine.core.models import PipelineContext, ContextBundle


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    ctx.bundle = ContextBundle(
        text=ctx.synthesized_context,
        chunks=ctx.pruned_chunks,
        diagnostics={
            "intent": {
                "task_type": ctx.intent.task_type,
                "is_follow_up": ctx.intent.is_follow_up,
                "skip_retrieval": ctx.intent.skip_retrieval,
            },
            "plan": {"sources": ctx.plan.sources, "k_vector": ctx.plan.k_vector},
            "routes": {"vector_index_name": ctx.routes.vector_index_name},
            "pruning": {
                "tokens_used": ctx.pruning_diagnostics.tokens_used,
                "chunks_selected": ctx.pruning_diagnostics.chunks_selected,
                "density": ctx.pruning_diagnostics.density,
            },
            "stage_meta": ctx.stage_meta,
            "subgraph": {
                "nodes": len(ctx.subgraph.nodes),
                "relationships": len(ctx.subgraph.relationships),
            },
        },
    )
    ctx.stage_meta["assembly"] = {"elapsed_ms": round((time.time() - t0) * 1000, 2)}
    return ctx
