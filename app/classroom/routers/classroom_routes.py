from fastapi import APIRouter, Depends, status
from app.core.config import SessionDep
from app.core.deps import get_current_user
from app.classroom.schemas import classroom_schema as sc
from app.classroom.services.classroom_service import create, update, get_by_id, delete_my_classroom, restore_my_classroom, list_by_school

router = APIRouter(prefix="/api/classroom", tags=["Classroom"])

@router.post("/create-classroom", status_code=status.HTTP_201_CREATED, response_model=sc.ClassRoomOut)
async def add_classroom(
    data: sc.CreateClassRoom,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await create(session, data)


@router.get("/get-classroom/{school_id}", response_model=sc.ClassRoomOut)
async def get_classroom(
    school_id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await get_by_id(session, school_id)


@router.get("/get-classrooms/{school_id}", response_model=list[sc.ClassRoomOut])
async def list_classrooms(
    school_id: int,             # pass as query param: /classroom?school_id=1
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await list_by_school(session, school_id)


@router.patch("/update-classroom/{id}", response_model=sc.ClassRoomOut)
async def update_classroom(
    id: int,
    data: sc.UpdateClassRoom,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await update(session, id, data)

@router.delete('/{classroom_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_classroom(
    classroom_id: int, 
    session: SessionDep, 
    user=Depends(get_current_user)
): 
    return await delete_my_classroom(session, classroom_id)


@router.post("/restore/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def restore_student(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await restore_my_classroom(session, id)