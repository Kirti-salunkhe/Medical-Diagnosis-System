from __future__ import annotations
from context_engine.core.models import PipelineContext
from context_engine.stages import (
    query_understanding, context_planning, context_routing,
    multi_source_retrieval, graph_anchor, subgraph_construction,
    enrichment, audit, bvcs_scoring, pruning, synthesis, assembly,
)

STAGE_ORDER = [
    ("query_understanding", query_understanding),
    ("context_planning", context_planning),
    ("context_routing", context_routing),
    ("retrieval", multi_source_retrieval),
    ("graph_anchor", graph_anchor),
    ("subgraph", subgraph_construction),
    ("enrichment", enrichment),
    ("audit", audit),
    ("scoring", bvcs_scoring),
    ("pruning", pruning),
    ("synthesis", synthesis),
    ("assembly", assembly),
]


class Pipeline:
    def __init__(self, graph, embedder, config: dict):
        self.graph = graph
        self.embedder = embedder
        self.config = {**config, "graph": graph, "embedder": embedder}

    def run(self, query: str, **kwargs) -> PipelineContext:
        ctx = PipelineContext(query=query)
        for k, v in kwargs.items():
            if hasattr(ctx, k):
                setattr(ctx, k, v)
        for _name, stage_mod in STAGE_ORDER:
            ctx = stage_mod.run(ctx, self.config)
            if ctx.intent.skip_retrieval and _name == "query_understanding":
                # Skip retrieval stages for greetings, jump to assembly
                ctx = assembly.run(ctx, self.config)
                break
        return ctx


def build_pipeline(graph, embedder, config: dict) -> Pipeline:
    return Pipeline(graph, embedder, config)
