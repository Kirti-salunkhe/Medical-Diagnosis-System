from __future__ import annotations
import re
import time
from context_engine.core.models import PipelineContext, Intent

GREETING_PATTERNS = re.compile(r"^\s*(hi|hello|hey|greetings|good\s+(morning|afternoon|evening))\b", re.I)
PRONOUN_PATTERNS = re.compile(r"\b(they|them|their|it|its|this|that|these|those|he|she|his|her)\b", re.I)

MEDICAL_LEXICON: dict[str, list[str]] = {
    "hba1c": ["glycated hemoglobin", "a1c", "hemoglobin a1c"],
    "mi": ["myocardial infarction", "heart attack"],
    "bp": ["blood pressure"],
    "ckd": ["chronic kidney disease"],
    "dm": ["diabetes mellitus", "diabetes"],
    "t2dm": ["type 2 diabetes", "type 2 diabetes mellitus"],
    "htn": ["hypertension", "high blood pressure"],
    "egfr": ["estimated glomerular filtration rate"],
    "bmi": ["body mass index"],
    "cbc": ["complete blood count"],
    "bmp": ["basic metabolic panel"],
    "cmp": ["comprehensive metabolic panel"],
}


def _expand_with_lexicon(query: str) -> list[tuple[str, float]]:
    variants: list[tuple[str, float]] = [(query, 1.0)]
    q_lower = query.lower()
    for abbr, expansions in MEDICAL_LEXICON.items():
        if abbr in q_lower:
            for exp in expansions:
                expanded = re.sub(re.escape(abbr), exp, q_lower, flags=re.I)
                variants.append((expanded, 0.85))
        for exp in expansions:
            if exp in q_lower:
                rewritten = re.sub(re.escape(exp), abbr, q_lower, flags=re.I)
                variants.append((rewritten, 0.75))
    seen, deduped = set(), []
    for v, w in variants:
        if v not in seen:
            seen.add(v)
            deduped.append((v, w))
    return deduped


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    query = ctx.query.strip()

    # Greeting short-circuit
    if GREETING_PATTERNS.match(query):
        ctx.intent = Intent(task_type="greeting", skip_retrieval=True)
        ctx.stage_meta["query_understanding"] = {"elapsed_ms": round((time.time() - t0) * 1000, 2), "skipped": True}
        return ctx

    # Intent extraction
    is_follow_up = bool(ctx.session_history) and len(query.split()) < 15
    has_pronouns = bool(PRONOUN_PATTERNS.search(query))
    task_type = "count" if re.search(r"\bhow many\b", query, re.I) else "query"

    ctx.intent = Intent(
        task_type=task_type,
        is_follow_up=is_follow_up,
        has_pronouns=has_pronouns,
    )

    # Follow-up rewrite using session history
    if (is_follow_up or has_pronouns) and ctx.session_history and not ctx.skip_query_rewrite:
        last = ctx.session_history[-1]
        prior_q = last.get("question", "")
        if prior_q and has_pronouns:
            ctx.query = f"{query} (context: {prior_q})"

    # Query expansion via lexicon
    ctx.query_variants = _expand_with_lexicon(ctx.query)

    ctx.stage_meta["query_understanding"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "task_type": ctx.intent.task_type,
        "is_follow_up": ctx.intent.is_follow_up,
        "variants_count": len(ctx.query_variants),
    }
    return ctx
