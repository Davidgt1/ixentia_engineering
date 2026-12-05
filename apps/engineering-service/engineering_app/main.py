from contextlib import asynccontextmanager

from fastapi import FastAPI
from ixentia_sdk import create_service_app

from engineering_app.infrastructure.store import init_db
from engineering_app.presentation.routes import router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = create_service_app(service_name="engineering-service", routers=[router])
app.router.lifespan_context = lifespan
