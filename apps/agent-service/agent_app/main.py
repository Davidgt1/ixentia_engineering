from contextlib import asynccontextmanager

from fastapi import FastAPI
from ixentia_sdk import create_service_app

from agent_app.infrastructure.db import init_db
from agent_app.presentation.routes import router
from agent_app.presentation.studio_routes import router as studio_router
from agent_app.presentation.workspace_routes import router as workspace_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = create_service_app(service_name="agent-service", routers=[router, workspace_router, studio_router])
app.router.lifespan_context = lifespan
