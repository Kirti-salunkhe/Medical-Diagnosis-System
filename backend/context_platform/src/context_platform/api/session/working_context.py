from __future__ import annotations
import os
import yaml
from pathlib import Path
from context_engine.core.models import DomainProfile
from context_engine.pipelines.context_os import build_pipeline
from context_engine.substrates.neo4j_substrate import Neo4jSubstrate
from context_engine.substrates.embedder import Embedder
from context_platform.api.storage.session_store.sqlite_store import SQLiteSessionStore


_pipeline_cache: dict[str, object] = {}
_session_store: SQLiteSessionStore | None = None


def _load_profile(profile_name: str) -> DomainProfile:
    base = Path(__file__).parents[5]
    yaml_path = base / "profiles" / f"{profile_name}.yaml"
    if not yaml_path.exists():
        return DomainProfile(profile_name=profile_name, display_name=profile_name)
    with open(yaml_path) as f:
        data = yaml.safe_load(f)
    return DomainProfile(
        profile_name=data.get("profile_name", profile_name),
        display_name=data.get("display_name", profile_name),
        data=data,
    )


def _get_session_store() -> SQLiteSessionStore:
    global _session_store
    if _session_store is None:
        db_path = os.getenv("SESSION_DB_PATH", "data/sessions.db")
        _session_store = SQLiteSessionStore(db_path)
    return _session_store


def _get_pipeline(profile_name: str, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
    cache_key = f"{profile_name}:{neo4j_uri}"
    if cache_key not in _pipeline_cache:
        profile = _load_profile(profile_name)
        try:
            from neo4j import GraphDatabase
            driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
            graph = Neo4jSubstrate(driver)
        except Exception:
            graph = None
        embedder = Embedder()
        config = {"profile": profile.data, "default_k_vector": int(os.getenv("DEFAULT_K_VECTOR", 30)),
                  "default_expand_hops": int(os.getenv("DEFAULT_EXPAND_HOPS", 2))}
        _pipeline_cache[cache_key] = build_pipeline(graph, embedder, config)
    return _pipeline_cache[cache_key]


class WorkingContext:
    def __init__(self, profile_name: str, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
        self.profile_name = profile_name
        self.neo4j_uri = neo4j_uri
        self.neo4j_user = neo4j_user
        self.neo4j_password = neo4j_password

    def read(self, query: str, session_id: str = "", run_id: str = "",
             token_budget: int = 6144, id100_target: float = 1.0,
             fill_after_target: bool = True, mode: str = "optimized",
             skip_query_rewrite: bool = False) -> dict:
        store = _get_session_store()
        history = store.get_history(session_id, limit=int(os.getenv("SESSION_CONTEXT_WINDOW", 5)))
        pipeline = _get_pipeline(self.profile_name, self.neo4j_uri, self.neo4j_user, self.neo4j_password)
        ctx = pipeline.run(
            query,
            session_history=history,
            session_id=session_id,
            run_id=run_id,
            token_budget=token_budget,
            id100_target=id100_target,
            fill_after_target=fill_after_target,
            mode=mode,
            skip_query_rewrite=skip_query_rewrite,
        )
        bundle = ctx.bundle
        return {
            "bundle_text": bundle.text if bundle else "",
            "bundle_chunks": [
                {"id": sc.chunk.id, "text": sc.chunk.text, "score": sc.score,
                 "metadata": sc.chunk.metadata}
                for sc in (bundle.chunks if bundle else [])
            ],
            "subgraph": {
                "nodes": [{"id": n.id, "labels": n.labels, "properties": n.properties}
                          for n in ctx.subgraph.nodes],
                "relationships": [{"source": r.source, "target": r.target, "type": r.type}
                                  for r in ctx.subgraph.relationships],
            },
            "stage_meta": ctx.stage_meta,
            "pruning_diagnostics": {
                "tokens_used": ctx.pruning_diagnostics.tokens_used,
                "chunks_selected": ctx.pruning_diagnostics.chunks_selected,
                "density": ctx.pruning_diagnostics.density,
                "target_met": ctx.pruning_diagnostics.target_met,
            },
            "intent": {
                "task_type": ctx.intent.task_type,
                "is_follow_up": ctx.intent.is_follow_up,
                "skip_retrieval": ctx.intent.skip_retrieval,
            },
            "query_rewritten": ctx.query,
            "query_variants": ctx.query_variants,
        }
