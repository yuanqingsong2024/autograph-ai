"""可信 GEO 闭环 API 主路由。"""

from fastapi import APIRouter

from backend.routers.geo_promotion_brand import router as brand_router
from backend.routers.geo_promotion_knowledge import router as knowledge_router
from backend.routers.geo_promotion_revision import router as revision_router
from backend.routers.geo_promotion_sources import router as sources_router
from backend.routers.geo_promotion_questions import router as questions_router
from backend.routers.geo_promotion_question_state import router as question_state_router
from backend.routers.geo_promotion_import import router as import_router
from backend.routers.geo_promotion_sampling import router as sampling_router
from backend.routers.geo_retention import router as retention_router
from backend.routers.geo_portfolio import router as portfolio_router
from backend.routers.geo_publication import router as publication_router
from backend.routers.geo_editor import router as editor_router
from backend.routers.geo_desk import router as desk_router
from backend.routers.geo_hub import router as hub_router
from backend.routers.geo_production import router as production_router
from backend.routers.geo_studio import router as studio_router
from backend.routers.geo_workspace import router as workspace_router
from backend.routers.geo_delivery import router as delivery_router
from backend.routers.geo_promotion_business import router as business_router
from backend.routers.geo_ai_visibility import router as ai_visibility_router


router = APIRouter(prefix="/api/v1/geo-promotion")
router.include_router(brand_router)
router.include_router(knowledge_router)
router.include_router(revision_router)
router.include_router(sources_router)
router.include_router(questions_router)
router.include_router(question_state_router)
router.include_router(import_router)
router.include_router(sampling_router)
router.include_router(retention_router)
router.include_router(delivery_router)
router.include_router(workspace_router)
router.include_router(studio_router)
router.include_router(production_router)
router.include_router(publication_router)
router.include_router(editor_router)
router.include_router(desk_router)
router.include_router(hub_router)
router.include_router(portfolio_router)
router.include_router(business_router)
router.include_router(ai_visibility_router)
