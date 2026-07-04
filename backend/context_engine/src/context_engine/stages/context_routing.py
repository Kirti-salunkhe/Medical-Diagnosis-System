from __future__ import annotations
import time
from context_engine.core.models import PipelineContext, RetrievalRoutes


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    profile = config.get("profile", {})
    engine_cfg = profile.get("engine", {}) if isinstance(profile, dict) else {}
    vector_indexes = engine_cfg.get("vector_indexes", [])
    primary_index = vector_indexes[0].get("index_name", "med_entity_emb") if vector_indexes else "med_entity_emb"

    ctx.routes = RetrievalRoutes(
        graph_store="neo4j",
        vector_label="Entity",
        embedding_property="embedding",
        text_property="description",
        vector_index_name=primary_index,
    )
    ctx.stage_meta["context_routing"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "vector_index": primary_index,
    }
    return ctx
