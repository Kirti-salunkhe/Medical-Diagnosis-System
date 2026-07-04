"""Stage 10: Pruning"""
from __future__ import annotations
import time
from context_engine.core.models import PipelineContext, PruningDiagnostics

CHARS_PER_TOKEN = 4


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // CHARS_PER_TOKEN)


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    budget = ctx.token_budget
    score_min = config.get("score_min", 0.0)
    id100_target = ctx.id100_target
    fill_after = ctx.fill_after_target

    candidates = [sc for sc in ctx.ranked_chunks if sc.score >= score_min]
    selected: list = []
    tokens_used = 0
    target_met = False

    for sc in candidates:
        tok = _estimate_tokens(sc.chunk.text)
        if tokens_used + tok > budget:
            if not fill_after or target_met:
                break
            continue
        selected.append(sc)
        tokens_used += tok
        density = (len(selected) * 100) / max(tokens_used, 1)
        if density >= id100_target * 100:
            target_met = True
            if not fill_after:
                break

    ctx.pruned_chunks = selected
    ctx.pruning_diagnostics = PruningDiagnostics(
        tokens_used=tokens_used,
        chunks_selected=len(selected),
        density=round((len(selected) * 100) / max(tokens_used, 1), 3),
        target_met=target_met,
    )
    ctx.stage_meta["pruning"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "chunks_selected": len(selected),
        "tokens_used": tokens_used,
        "budget": budget,
        "target_met": target_met,
    }
    return ctx
