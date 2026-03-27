from fastapi import APIRouter, Depends, status, Query
from app.db.config import SessionDep
from app.account.deps import get_current_user
from app.teacher import schemas as sc
from app.teacher.services import create, list_by_school, get_by_id

router = APIRouter()

@router.post("/teacher", status_code=status.HTTP_201_CREATED, response_model=sc.TeacherOut)
async def add_teacher(
    data: sc.CreateTeacher,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await create(session, data)


@router.get("/teacher/{id}", response_model=sc.TeacherOut)
async def get_teacher(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await get_by_id(session, id)


@router.get("/teachers/{school_id}", response_model=list[sc.TeacherOut])
async def list_teachers(
    school_id: int,     
    session: SessionDep,
    user=Depends(get_current_user),
    limit: int = Query(default=5, ge=1, le=100),
    page: int = Query(default=1, ge=1),
):
    return await list_by_school(session, school_id)
