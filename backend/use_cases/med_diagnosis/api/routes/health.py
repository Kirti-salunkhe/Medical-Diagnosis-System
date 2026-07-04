from fastapi import APIRouter
import os
import sqlite3
from pathlib import Path

router = APIRouter()


@router.get("/health")
async def health():
    db_path = os.getenv("MED_DB_PATH", str(Path(__file__).parents[3] / "data" / "med.db"))
    sqlite_ok = Path(db_path).exists()
    sqlite_tables = 0
    if sqlite_ok:
        try:
            conn = sqlite3.connect(db_path)
            sqlite_tables = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
            conn.close()
        except Exception:
            sqlite_ok = False

    from use_cases.med_diagnosis.core.neo4j import ping
    neo4j_primary = ping("primary")
    neo4j_backup = ping("backup")

    return {
        "status": "ok",
        "sqlite": {"ok": sqlite_ok, "tables": sqlite_tables, "path": db_path},
        "neo4j": {"primary": neo4j_primary, "backup": neo4j_backup},
        "platform_ready": True,
    }
