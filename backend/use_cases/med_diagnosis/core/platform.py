from __future__ import annotations
import os
import sys
from pathlib import Path

# Ensure context_engine and context_platform are importable
_root = Path(__file__).parents[3]
for pkg in ["context_engine/src", "context_platform/src"]:
    p = str(_root / pkg)
    if p not in sys.path:
        sys.path.insert(0, p)

from context_platform.api.session.working_context import WorkingContext

_wc_cache: dict[str, WorkingContext] = {}


def _get_wc(neo4j_target: str = "backup") -> WorkingContext:
    if neo4j_target not in _wc_cache:
        if neo4j_target == "primary":
            uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
            user = os.getenv("NEO4J_USER", "neo4j")
            pwd = os.getenv("NEO4J_PASSWORD", "password")
        else:
            uri = os.getenv("NEO4J_BACKUP_URI", os.getenv("NEO4J_URI", "bolt://localhost:7687"))
            user = os.getenv("NEO4J_BACKUP_USER", os.getenv("NEO4J_USER", "neo4j"))
            pwd = os.getenv("NEO4J_BACKUP_PASSWORD", os.getenv("NEO4J_PASSWORD", "password"))
        profile = os.getenv("CONTEXT_OS_PROFILE", "med_diagnosis")
        _wc_cache[neo4j_target] = WorkingContext(profile, uri, user, pwd)
    return _wc_cache[neo4j_target]


def query(
    question: str,
    token_budget: int = 6144,
    id100_target: float = 1.0,
    fill_after_target: bool = True,
    mode: str = "optimized",
    session_id: str = "",
    run_id: str = "",
    skip_query_rewrite: bool = False,
    neo4j_target: str = "backup",
) -> dict:
    wc = _get_wc(neo4j_target)
    return wc.read(
        query=question,
        session_id=session_id,
        run_id=run_id,
        token_budget=token_budget,
        id100_target=id100_target,
        fill_after_target=fill_after_target,
        mode=mode,
        skip_query_rewrite=skip_query_rewrite,
    )
