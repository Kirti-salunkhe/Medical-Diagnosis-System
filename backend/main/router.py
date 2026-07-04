from fastapi import APIRouter
from use_cases.med_diagnosis.api.routes.chat import router as chat_router
from use_cases.med_diagnosis.api.routes.health import router as health_router
from use_cases.med_diagnosis.api.routes.neo4j_target import router as neo4j_router

api_router = APIRouter(prefix="/api")

med_router = APIRouter(prefix="/use-cases/med-diagnosis")
med_router.include_router(health_router)
med_router.include_router(chat_router)
med_router.include_router(neo4j_router)

api_router.include_router(med_router)
