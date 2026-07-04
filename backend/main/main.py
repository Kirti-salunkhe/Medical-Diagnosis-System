import sys
import os
from pathlib import Path

# Add packages to path
_root = Path(__file__).parents[1]
for pkg in ["context_engine/src", "context_platform/src", "."]:
    p = str(_root / pkg)
    if p not in sys.path:
        sys.path.insert(0, p)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from main.router import api_router

app = FastAPI(title="ContextOS Medical Diagnosis", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
async def root():
    return {"service": "ContextOS Medical Diagnosis API", "version": "1.0.0"}
