from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Dict, Any
from .auth import verify_api_key
from .docker_service import docker_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(verify_api_key)])


@router.get("/containers", response_model=List[Dict[str, Any]])
async def list_containers(all: bool = Query(True, description="Show all containers")):
    """List all Docker containers."""
    try:
        return docker_service.list_containers(all_containers=all)
    except Exception as e:
        logger.error(f"Error in list_containers: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/containers/{container_id}", response_model=Dict[str, Any])
async def get_container(container_id: str):
    """Get detailed information about a specific container."""
    try:
        return docker_service.get_container(container_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error in get_container: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/containers/{container_id}/start", response_model=Dict[str, str])
async def start_container(container_id: str):
    """Start a container."""
    try:
        return docker_service.start_container(container_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error in start_container: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/containers/{container_id}/stop", response_model=Dict[str, str])
async def stop_container(container_id: str):
    """Stop a container."""
    try:
        return docker_service.stop_container(container_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error in stop_container: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/containers/{container_id}/restart", response_model=Dict[str, str])
async def restart_container(container_id: str):
    """Restart a container."""
    try:
        return docker_service.restart_container(container_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error in restart_container: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/containers/{container_id}", response_model=Dict[str, str])
async def remove_container(container_id: str, force: bool = Query(False)):
    """Remove a container."""
    try:
        return docker_service.remove_container(container_id, force=force)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error in remove_container: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/containers/{container_id}/logs")
async def get_logs(container_id: str, tail: int = Query(100, ge=1, le=1000)):
    """Get container logs."""
    try:
        logs = docker_service.get_logs(container_id, tail=tail)
        return {"container_id": container_id, "logs": logs}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error in get_logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/containers/{container_id}/stats", response_model=Dict[str, Any])
async def get_stats(container_id: str):
    """Get container resource usage statistics."""
    try:
        return docker_service.get_stats(container_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error in get_stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

