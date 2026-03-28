from fastapi import APIRouter, Depends, status, Query
from app.db.config import SessionDep
from app.account.deps import get_current_user
from app.teacher import schemas as sc
from app.teacher.services import create, list_by_school, get_by_id, delete_one_teacher, restore_one_teacher, create_user_without_password

router = APIRouter(prefix="/api/teacher", tags=["Teachers"])

@router.post("make-user-teacher/", status_code=status.HTTP_201_CREATED, response_model=sc.TeacherOut)
async def add_teacher(
    data: sc.MakeUserTeacher,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await create(session, data)

@router.post(
    "/add/{school_id}",
    response_model=sc.TeacherOut,
    status_code=status.HTTP_201_CREATED,
)
async def register_teacher_user(
    school_id: int,
    payload: sc.CreateTeacher,
    session: SessionDep,
    current_user=Depends(get_current_user),
):
    new_user = await create_user_without_password(session=session, data=payload, school_id=school_id)
    return new_user



@router.get("/{id}", response_model=sc.TeacherOut)
async def get_teacher(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await get_by_id(session, id)


@router.get("/list/{school_id}", response_model=list[sc.TeacherOut])
async def list_teachers(
    school_id: int,     
    session: SessionDep,
    user=Depends(get_current_user),
    limit: int = Query(default=5, ge=1, le=100),
    page: int = Query(default=1, ge=1),
):
    return await list_by_school(session, school_id)


@router.delete('/{id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_teacher(
    id: int, 
    session: SessionDep, 
    user=Depends(get_current_user)
): 
    return await delete_one_teacher(session, id)


@router.post("/restore/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def restore_teacher(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await restore_one_teacher(session, id)