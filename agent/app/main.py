import asyncio
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import router
from .config import settings
from .websocket import ws_server
from .event_watcher import event_watcher
from .resource_monitor import resource_monitor
from .log_watcher import log_watcher

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Docker Agent API",
    description="API for managing Docker containers with push notifications",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "docker-agent",
        "websocket_clients": len(ws_server.clients),
        "monitoring": {
            "event_watcher": event_watcher.running,
            "resource_monitor": resource_monitor.running,
            "log_watcher": log_watcher.running
        }
    }


@app.on_event("startup")
async def startup_event():
    """Start all services."""
    logger.info(f"Starting Docker Agent API on {settings.agent_host}:{settings.agent_port}")
    
    # Start WebSocket server as background task
    asyncio.create_task(ws_server.start())
    
    logger.info("Startup complete")


@app.on_event("shutdown")
async def shutdown_event():
    """Stop all services."""
    logger.info("Shutting down services...")
    
    await event_watcher.stop()
    await resource_monitor.stop()
    await log_watcher.stop()
    await ws_server.stop()
    
    logger.info("All services stopped")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.agent_host,
        port=settings.agent_port,
        reload=False
    )

