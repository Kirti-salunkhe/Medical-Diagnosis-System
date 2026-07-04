from __future__ import annotations
import uuid
import os
from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from use_cases.med_diagnosis.schemas.chat import MedChatRequest, MedChatResponse
from use_cases.med_diagnosis.agents.chat_graph import stream_chat
from context_platform.api.storage.session_store.sqlite_store import SQLiteSessionStore

router = APIRouter()

_store: SQLiteSessionStore | None = None


def get_store() -> SQLiteSessionStore:
    global _store
    if _store is None:
        db_path = os.getenv("SESSION_DB_PATH", "data/sessions.db")
        _store = SQLiteSessionStore(db_path)
    return _store


@router.post("/chat/stream")
async def chat_stream(body: MedChatRequest, x_user_id: str = Header(default="")):
    session_id = body.session_id or str(uuid.uuid4())
    run_id = str(uuid.uuid4())
    store = get_store()
    store.ensure_session(session_id, x_user_id)

    async def event_generator():
        async for chunk in stream_chat(
            question=body.question,
            mode=body.mode,
            session_id=session_id,
            run_id=run_id,
            max_rows=body.max_rows,
            neo4j_target=body.neo4j_target,
            session_store=store,
        ):
            yield chunk

    return StreamingResponse(event_generator(), media_type="text/event-stream",
                              headers={"X-Session-Id": session_id, "X-Run-Id": run_id,
                                       "Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/chat", response_model=MedChatResponse)
async def chat_single(body: MedChatRequest, x_user_id: str = Header(default="")):
    session_id = body.session_id or str(uuid.uuid4())
    run_id = str(uuid.uuid4())
    store = get_store()
    store.ensure_session(session_id, x_user_id)

    result_data = {}
    async for chunk in stream_chat(
        question=body.question, mode=body.mode, session_id=session_id,
        run_id=run_id, max_rows=body.max_rows, neo4j_target=body.neo4j_target,
        session_store=store,
    ):
        if chunk.startswith("event: result"):
            import json
            data_line = [l for l in chunk.split("\n") if l.startswith("data:")]
            if data_line:
                result_data = json.loads(data_line[0][5:])

    return MedChatResponse(
        ok=result_data.get("ok", True),
        answer_text=result_data.get("answer_text", ""),
        generated_sql=result_data.get("generated_sql"),
        generated_cypher=result_data.get("generated_cypher"),
        sql_error=result_data.get("sql_error"),
        rows=result_data.get("rows", []),
        follow_up_questions=result_data.get("follow_up_questions", []),
        pattern=result_data.get("pattern", ""),
        platform=result_data.get("platform", {}),
        mode=body.mode,
        run_id=run_id,
        session_id=session_id,
    )


@router.post("/chat/reset")
async def reset_session(body: dict):
    session_id = body.get("session_id", "")
    if session_id:
        get_store().archive_session(session_id)
    return {"ok": True, "session_id": session_id}


@router.get("/chat/sessions")
async def list_sessions(x_user_id: str = Header(default="")):
    return get_store().list_sessions(x_user_id)


@router.get("/chat/sessions/{session_id}/transcript")
async def get_transcript(session_id: str):
    return get_store().get_transcript(session_id)


@router.delete("/chat/sessions/{session_id}")
async def delete_session(session_id: str):
    get_store().delete_session(session_id)
    return {"ok": True}


@router.get("/chat/runs/{run_id}")
async def get_run(run_id: str):
    run = get_store().get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run


@router.get("/chat/runs/{run_id}/sql")
async def get_run_sql(run_id: str):
    run = get_store().get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return {"sql": run.get("sql"), "rows": run.get("rows", [])}


@router.get("/chat/runs/{run_id}/kg")
async def get_run_kg(run_id: str):
    run = get_store().get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    plat = run.get("platform", {})
    return {"subgraph": plat.get("subgraph", {}), "bundle_text": plat.get("bundle_text", "")}
