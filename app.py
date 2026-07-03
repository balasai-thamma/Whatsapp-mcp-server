"""
Application entry point.

Starts a single Uvicorn server that serves:
  - REST endpoints (health check, WhatsApp webhook) via FastAPI
  - The MCP tool/resource gateway (SSE transport) via FastMCP, mounted at /mcp

Run with:
    python app.py
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from config import get_settings
from database.database import init_db
from mcp_server.registry import mcp
from routes.health import router as health_router
from routes.webhook import router as webhook_router
from utils.logger import get_logger

settings = get_settings()
logger = get_logger(__name__)

# FastMCP's SSE ASGI sub-app. We mount this at "/mcp" below, and the SSE
# endpoint itself lives at "/sse" within it, so clients connect to /mcp/sse.
mcp_app = mcp.http_app(path="/sse", transport="sse")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Note: FastAPI ignores @app.on_event(...) handlers whenever a custom
    # `lifespan` is supplied, so DB init and the FastMCP session manager
    # both have to live in this single combined lifespan.
    init_db()
    logger.info("Database initialized")
    logger.info("MCP SSE endpoint available at /mcp/sse")
    async with mcp_app.router.lifespan_context(mcp_app):
        yield


def create_app() -> FastAPI:
    application = FastAPI(
        title="WhatsApp MCP Server",
        description="A Model Context Protocol server for the WhatsApp Cloud API.",
        version="1.0.0",
        lifespan=lifespan,
    )

    application.include_router(health_router, tags=["health"])
    application.include_router(webhook_router, tags=["webhook"])
    application.mount("/mcp", mcp_app)

    return application


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level=settings.log_level.lower(),
    )
