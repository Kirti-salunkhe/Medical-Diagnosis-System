from __future__ import annotations
import time
import hashlib
from context_engine.core.models import PipelineContext, ContextChunk, SubgraphNode, SubgraphRelationship

NODE_TEXT_FIELDS: dict[str, list[str]] = {
    "Patient": ["patient_id", "mrn", "age", "sex", "primary_diagnosis"],
    "Diagnosis": ["icd10_code", "snomed_code", "description", "certainty"],
    "LabResult": ["test_name", "result_value", "unit", "abnormal_flag", "reference_range"],
    "Medication": ["drug_name", "dose", "route", "status"],
    "Symptom": ["name", "description", "severity"],
    "Provider": ["name", "specialty"],
    "Encounter": ["encounter_type", "encounter_date"],
    "Table": ["tableName", "description"],
    "Column": ["columnName", "dataType", "description"],
    "BusinessTerm": ["term", "definition"],
}


def _node_to_text(node_data: dict) -> str:
    labels = node_data.get("labels", ["Node"])
    label = labels[0] if labels else "Node"
    props = node_data.get("properties", {})
    fields = NODE_TEXT_FIELDS.get(label, list(props.keys())[:5])
    parts = [f"Node ({label}) id={node_data.get('id', '')}"]
    for f in fields:
        if f in props and props[f] is not None:
            parts.append(f"{f}={props[f]}")
    return " | ".join(parts)


def run(ctx: PipelineContext, config: dict) -> PipelineContext:
    t0 = time.time()
    graph = config.get("graph")
    profile = config.get("profile", {})
    engine_cfg = profile.get("engine", {}) if isinstance(profile, dict) else {}
    sg_cfg = engine_cfg.get("subgraph", {})
    max_hops = sg_cfg.get("max_hops", 2)
    max_nodes = sg_cfg.get("max_nodes", 200)
    labels_allow = set(sg_cfg.get("labels_allowlist", []))
    rel_allow = set(sg_cfg.get("relationship_types_allowlist", []))

    if graph is None or not ctx.seed_node_ids:
        ctx.stage_meta["subgraph"] = {"elapsed_ms": 0, "nodes": 0, "skipped": True}
        return ctx

    try:
        sg_data = graph.expand_subgraph(
            ctx.seed_node_ids[:20], max_hops=max_hops, max_nodes=max_nodes,
            labels_allow=labels_allow, rel_allow=rel_allow
        )
    except Exception:
        sg_data = {"nodes": [], "relationships": []}

    seen_ids = {c.id for c in ctx.raw_chunks}
    for node in sg_data.get("nodes", []):
        nid = node.get("id", "")
        ctx.subgraph.nodes.append(SubgraphNode(
            id=nid, labels=node.get("labels", []), properties=node.get("properties", {})
        ))
        if nid not in seen_ids:
            text = _node_to_text(node)
            cid = hashlib.md5(text.encode()).hexdigest()[:12]
            ctx.raw_chunks.append(ContextChunk(
                id=cid, text=text,
                metadata={"seed_source": "subgraph", "node_id": nid, "labels": node.get("labels", [])},
            ))
            seen_ids.add(nid)

    for rel in sg_data.get("relationships", []):
        ctx.subgraph.relationships.append(SubgraphRelationship(
            source=rel.get("source", ""), target=rel.get("target", ""),
            type=rel.get("type", ""), properties=rel.get("properties", {}),
        ))

    ctx.stage_meta["subgraph"] = {
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
        "nodes": len(ctx.subgraph.nodes),
        "relationships": len(ctx.subgraph.relationships),
        "new_chunks": len(ctx.raw_chunks),
    }
    return ctx
