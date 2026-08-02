from fastapi import Request

from app.services.search_service import SearchService


def get_search_service(request: Request) -> SearchService:
    """Return the request-scoped SearchService backed by the lifespan-loaded engine."""
    return request.app.state.search_service
