from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()
_current_target = {"value": "backup"}


class TargetBody(BaseModel):
    target: str  # "primary" or "backup"


@router.put("/neo4j/target")
async def set_target(body: TargetBody):
    if body.target not in ("primary", "backup"):
        return {"ok": False, "error": "target must be 'primary' or 'backup'"}
    _current_target["value"] = body.target
    return {"ok": True, "target": body.target}


@router.get("/neo4j/target")
async def get_target():
    return {"target": _current_target["value"]}
