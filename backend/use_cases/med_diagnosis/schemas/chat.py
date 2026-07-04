from pydantic import BaseModel, Field
from typing import Any, Optional


class MedChatRequest(BaseModel):
    question: str
    mode: str = "optimized"
    session_id: str = ""
    max_rows: int = Field(default=100, le=500)
    neo4j_target: str = "backup"


class MedChatResponse(BaseModel):
    ok: bool
    answer_text: str
    generated_sql: Optional[str] = None
    generated_cypher: Optional[str] = None
    sql_error: Optional[str] = None
    rows: list[Any] = []
    follow_up_questions: list[str] = []
    pattern: str = ""
    platform: dict[str, Any] = {}
    mode: str = ""
    run_id: str = ""
    session_id: str = ""
