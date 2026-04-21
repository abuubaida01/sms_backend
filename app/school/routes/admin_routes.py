from fastapi import APIRouter, status, Depends, Query, HTTPException
from app.school.schemas import admin_schemas as sc
from app.core.config import SessionDep
from app.school.services import admin_services
from app.core.deps import get_current_user

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=sc.AdminOut)
async def assign_admin(
    data: sc.AdminCreate,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await admin_services.create(data=data, session=session, owner_id=user.id)


@router.get("/list/{school_id}", response_model=list[sc.AdminUserOut])
async def list_admins(
    school_id: int,           
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await admin_services.list_by_school(school_id=school_id, session=session, owner_id=user.id)


@router.get('/retrieve/{admin_id}', response_model=sc.AdminUserOut)
async def get_admin(
    admin_id: int, 
    session: SessionDep, 
    user = Depends(get_current_user)
): 
    print('\n admin_id', admin_id)
    return await admin_services.get_on_admin(admin_id=admin_id, session=session)


@router.delete("/remove/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_admin(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    await admin_services.delete(id=id, owner_id=user.id, session=session)