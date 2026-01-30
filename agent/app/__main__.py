import uvicorn
from .config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.agent_host,
        port=settings.agent_port,
        log_level="info",
        access_log=True
    )

