from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Intent:
    task_type: str = "query"
    entities_guess: list[str] = field(default_factory=list)
    is_follow_up: bool = False
    has_pronouns: bool = False
    skip_retrieval: bool = False


@dataclass
class RetrievalPlan:
    sources: list[str] = field(default_factory=lambda: ["graph_vector"])
    k_vector: int = 20
    expand_hops: int = 2


@dataclass
class RetrievalRoutes:
    graph_store: str = "neo4j"
    vector_label: str = "Entity"
    embedding_property: str = "embedding"
    text_property: str = "description"
    vector_index_name: str = "med_entity_emb"


@dataclass
class ContextChunk:
    id: str
    text: str
    embedding: Optional[list[float]] = None
    metadata: dict[str, Any] = field(default_factory=dict)
    score: float = 0.0


@dataclass
class ScoredChunk:
    chunk: ContextChunk
    score: float
    axis_a: float = 0.0
    axis_b: float = 0.0
    axis_c: float = 0.0


@dataclass
class SubgraphNode:
    id: str
    labels: list[str]
    properties: dict[str, Any]


@dataclass
class SubgraphRelationship:
    source: str
    target: str
    type: str
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass
class Subgraph:
    nodes: list[SubgraphNode] = field(default_factory=list)
    relationships: list[SubgraphRelationship] = field(default_factory=list)


@dataclass
class PruningDiagnostics:
    tokens_used: int = 0
    chunks_selected: int = 0
    density: float = 0.0
    target_met: bool = False


@dataclass
class ContextBundle:
    text: str = ""
    chunks: list[ScoredChunk] = field(default_factory=list)
    diagnostics: dict[str, Any] = field(default_factory=dict)


@dataclass
class PipelineContext:
    query: str
    session_history: list[dict] = field(default_factory=list)
    intent: Intent = field(default_factory=Intent)
    plan: RetrievalPlan = field(default_factory=RetrievalPlan)
    routes: RetrievalRoutes = field(default_factory=RetrievalRoutes)
    query_variants: list[tuple[str, float]] = field(default_factory=list)
    query_embedding: Optional[list[float]] = None
    raw_chunks: list[ContextChunk] = field(default_factory=list)
    seed_node_ids: list[str] = field(default_factory=list)
    enriched_chunks: list[ContextChunk] = field(default_factory=list)
    ranked_chunks: list[ScoredChunk] = field(default_factory=list)
    pruned_chunks: list[ScoredChunk] = field(default_factory=list)
    synthesized_context: str = ""
    subgraph: Subgraph = field(default_factory=Subgraph)
    stage_meta: dict[str, Any] = field(default_factory=dict)
    pruning_diagnostics: PruningDiagnostics = field(default_factory=PruningDiagnostics)
    session_id: str = ""
    run_id: str = ""
    token_budget: int = 6144
    id100_target: float = 1.0
    fill_after_target: bool = True
    mode: str = "optimized"
    skip_query_rewrite: bool = False
    bundle: Optional[ContextBundle] = None


@dataclass
class DomainProfile:
    profile_name: str
    display_name: str
    data: dict[str, Any] = field(default_factory=dict)

    def get(self, *keys, default=None):
        d = self.data
        for k in keys:
            if not isinstance(d, dict):
                return default
            d = d.get(k, {})
        return d if d != {} else default
