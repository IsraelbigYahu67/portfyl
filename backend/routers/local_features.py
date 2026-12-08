"""Route manifest for owner-only features in the local edition."""

from fastapi import APIRouter

from routers.analytics import tax_report


router = APIRouter()
router.add_api_route(
    "/analytics/tax-report",
    tax_report,
    methods=["GET"],
    tags=["analytics"],
)
