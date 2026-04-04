from fastapi import APIRouter, status, Depends, Query, HTTPException
from app.school.schemas import school_schemas as sc
from app.db.config import SessionDep
from app.school.services.school_services import create_new_school
from app.school.repository import SchoolRepository, AdminRepository
from app.account.deps import get_current_user
import string
import random
from app.common.exceptions import PermissionException


router = APIRouter()



# -------------------------
# School Dashboard 
# --------------------------

@router.get("/dashboard/{school_id}", status_code=status.HTTP_200_OK)
async def dashboard_anslysis(
    session: SessionDep, 
    user = Depends(get_current_user)
): 
    pass 


# ---------------------------------------------------------------------------
# School
# ---------------------------------------------------------------------------
@router.post("/create-school", status_code=status.HTTP_201_CREATED)
async def create_school(
    data: sc.SchoolBase,
    session: SessionDep,
    user=Depends(get_current_user),
):  
    try:
        slug = "".join(random.sample(string.ascii_lowercase, 23) + random.sample(string.ascii_uppercase, 23) + random.sample("0123456789", 10))
        slug = "".join(random.sample(slug, 50))
    except: 
        slug = "".join(random.sample(string.ascii_lowercase, 23))

    new_school = await create_new_school(session=session, data=data, owner_id=user.id, slug=slug)
    return {"success": True, "results": new_school}


@router.get("/get-my-schools", status_code=status.HTTP_200_OK, response_model=list[sc.SchoolList])
async def get_owner_schools(
    session: SessionDep,
    user=Depends(get_current_user),
    limit: int = Query(default=5, ge=1, le=100),
    page: int = Query(default=1, ge=1),
):
    return await SchoolRepository(session).get_list_of_owner_schools(owner_id=user.id)

@router.get('/retrieve/{id}', status_code=status.HTTP_200_OK, response_model=sc.SchoolBase)
async def get_my_school(
    id: int,
    session: SessionDep, 
    user = Depends(get_current_user)
): 
    repo = SchoolRepository(session)
    school = await repo.get_by_id(id=id)  
    if school.owner_id != user.id:
        raise PermissionException("You do not have permission to update this school")
    return school

@router.patch("/update/{id}", status_code=status.HTTP_200_OK)
async def update_school(
    id: int,
    data: sc.SchoolUpdate,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await SchoolRepository(session).update_school(id=id, data=data, owner_id=user.id)


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------
@router.post("/admin", status_code=status.HTTP_201_CREATED, response_model=sc.AdminOut)
async def assign_admin(
    data: sc.AdminCreate,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await AdminRepository(session).create(data=data, owner_id=user.id)


@router.get("/admins/{school_id}", response_model=list[sc.AdminOut])
async def list_admins(
    school_id: int,           
    session: SessionDep,
    limit: int = Query(default=5, ge=1, le=100),
    page: int = Query(default=1, ge=1),
    user=Depends(get_current_user),
):
    return await AdminRepository(session).list_by_school(school_id=school_id, owner_id=user.id)


@router.get('/admin/{admin_id}', response_model=sc.AdminUserOut)
async def get_admin(
    admin_id: int, 
    session: SessionDep, 
    user = Depends(get_current_user)
): 
    admin_record = await AdminRepository(session).get_on_admin(admin_id=admin_id)
    
    if not admin_record:
        raise HTTPException(status_code=404, detail="Admin record not found")
    return admin_record.user


@router.delete("/admin/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_admin(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    await AdminRepository(session).delete(id=id, owner_id=user.id)