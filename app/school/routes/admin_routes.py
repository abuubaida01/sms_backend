from fastapi import APIRouter, status, Depends, Query, HTTPException
from app.school.schemas import admin_schemas as sc
from app.db.config import SessionDep
from app.school.repository import AdminRepository
from app.common.deps import get_current_user

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=sc.AdminOut)
async def assign_admin(
    data: sc.AdminCreate,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await AdminRepository(session).create(data=data, owner_id=user.id)


@router.get("/{school_id}", response_model=list[sc.AdminOut])
async def list_admins(
    school_id: int,           
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await AdminRepository(session).list_by_school(school_id=school_id, owner_id=user.id)


@router.get('/{admin_id}', response_model=sc.AdminUserOut)
async def get_admin(
    admin_id: int, 
    session: SessionDep, 
    user = Depends(get_current_user)
): 
    admin_record = await AdminRepository(session).get_on_admin(admin_id=admin_id)
    
    if not admin_record:
        raise HTTPException(status_code=404, detail="Admin record not found")
    return admin_record.user


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_admin(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    await AdminRepository(session).delete(id=id, owner_id=user.id)