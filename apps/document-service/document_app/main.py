from contextlib import asynccontextmanager

from fastapi import FastAPI
from ixentia_sdk import create_service_app

from document_app.infrastructure.db import init_db
from document_app.presentation.library_routes import router as library_router
from document_app.presentation.routes import router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = create_service_app(service_name="document-service", routers=[library_router, router])
app.router.lifespan_context = lifespan
