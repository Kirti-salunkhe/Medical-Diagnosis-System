from __future__ import annotations
import time
from context_engine.core.models import PipelineContext, RetrievalPlan


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    k = config.get("default_k_vector", 20)
    hops = config.get("default_expand_hops", 2)
    sources = ["graph_vector", "subgraph_expand"]
    if ctx.intent.task_type == "count":
        sources.append("bm25")
    ctx.plan = RetrievalPlan(sources=sources, k_vector=k, expand_hops=hops)
    ctx.stage_meta["context_planning"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "sources": sources,
        "k_vector": k,
    }
    return ctx
