from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import router
from .config import settings
from .mcp_server import mcp, mcp_authenticated_app
from .seed_data import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    seed_database()
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie API",
    description="Diet-safe food commerce and authenticated MCP tools powered by the official competition dataset.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/", mcp_authenticated_app())

