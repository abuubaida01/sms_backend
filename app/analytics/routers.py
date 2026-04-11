from fastapi import APIRouter, Depends, status
from app.db.config import SessionDep
from app.common.deps import get_current_user
from app.analytics.repository import AnalyticsRepository

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/school/{school_id}", status_code=status.HTTP_200_OK)
async def school_dashboard(
    school_id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await AnalyticsRepository(session).get_school_dashboard(
        school_id=school_id,
        user_id=user.id,
    )