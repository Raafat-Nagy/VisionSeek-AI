from app.api.routes.dataset import router as dataset_router
from app.api.routes.health import router as health_router
from app.api.routes.index import router as index_router
from app.api.routes.search import router as search_router

all_routers = [
    health_router,
    search_router,
    index_router,
    dataset_router,
]
