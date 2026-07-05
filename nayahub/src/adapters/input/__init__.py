from .http_routes import router as legal_router
from .auth_routes import router as auth_router

__all__ = ["legal_router", "auth_router"]
