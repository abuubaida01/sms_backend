from fastapi import APIRouter, Depends, status
from app.db.config import SessionDep
from app.account.deps import get_current_user
from app.classroom import schemas as sc
from app.classroom.services import ClassRoomRepository
router = APIRouter()

# ---------------------------------------------------------------------------
# ClassRoom
# ---------------------------------------------------------------------------
@router.post("/create-classroom", status_code=status.HTTP_201_CREATED, response_model=sc.ClassRoomOut)
async def add_classroom(
    data: sc.CreateClassRoom,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await ClassRoomRepository(session).create(data)


@router.get("/get-classroom/{school_id}", response_model=sc.ClassRoomOut)
async def get_classroom(
    school_id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await ClassRoomRepository(session).get_by_id(school_id)


@router.get("/get-classrooms/{school_id}", response_model=list[sc.ClassRoomOut])
async def list_classrooms(
    school_id: int,             # pass as query param: /classroom?school_id=1
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await ClassRoomRepository(session).list_by_school(school_id)


@router.patch("/update-classroom/{id}", response_model=sc.ClassRoomOut)
async def update_classroom(
    id: int,
    data: sc.UpdateClassRoom,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await ClassRoomRepository(session).update(id, data)

