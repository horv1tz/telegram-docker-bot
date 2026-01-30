from aiogram import Router
from . import common, containers, servers, navigation

def get_router() -> Router:
    """Get combined router with all handlers."""
    router = Router()
    router.include_router(common.router)
    router.include_router(servers.router)
    router.include_router(navigation.router)
    router.include_router(containers.router)
    return router
