from __future__ import annotations
import os
from functools import lru_cache

_drivers: dict[str, object] = {}


def _make_driver(uri: str, user: str, password: str):
    from neo4j import GraphDatabase
    return GraphDatabase.driver(uri, auth=(user, password))


def get_driver(target: str = "backup"):
    key = target
    if key not in _drivers:
        if target == "primary":
            uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
            user = os.getenv("NEO4J_USER", "neo4j")
            pwd = os.getenv("NEO4J_PASSWORD", "password")
        else:
            uri = os.getenv("NEO4J_BACKUP_URI", os.getenv("NEO4J_URI", "bolt://localhost:7687"))
            user = os.getenv("NEO4J_BACKUP_USER", os.getenv("NEO4J_USER", "neo4j"))
            pwd = os.getenv("NEO4J_BACKUP_PASSWORD", os.getenv("NEO4J_PASSWORD", "password"))
        try:
            _drivers[key] = _make_driver(uri, user, pwd)
        except Exception:
            _drivers[key] = None
    return _drivers[key]


def ping(target: str = "backup") -> bool:
    driver = get_driver(target)
    if driver is None:
        return False
    try:
        with driver.session() as s:
            s.run("RETURN 1")
        return True
    except Exception:
        return False


def reset_drivers():
    _drivers.clear()
