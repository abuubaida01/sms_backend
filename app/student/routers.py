from fastapi import APIRouter, Depends, status, Query, UploadFile, File
from app.db.config import SessionDep
from app.account.deps import get_current_user
from app.student import schemas as sc
from app.student.services import create, get_by_id, list_by_class, update, bulk_upload
from app.common.exceptions import BadRequestException

router = APIRouter()

@router.post("/student", status_code=status.HTTP_201_CREATED, response_model=sc.StudentOut)
async def add_student(
    data: sc.CreateStudent,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await create(session=session, data=data)


@router.get("/student/{id}", response_model=sc.StudentOut)
async def get_student(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await get_by_id(session=session, id=id)


@router.get("/students/{class_id}", response_model=list[sc.StudentOut])
async def list_students(
    class_id: int,             
    session: SessionDep,
    user=Depends(get_current_user),
    limit: int = Query(default=5, ge=1, le=100),
    page: int = Query(default=1, ge=1),
):
    return await list_by_class(session=session, class_id=class_id)


@router.patch("/student/{id}", response_model=sc.StudentOut)
async def update_student(
    id: int,
    data: sc.UpdateStudent,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await update(session, id, data)



router.post("/student/bulk-upload", response_model=sc.BulkUploadResult)
async def bulk_upload_students(
    session: SessionDep,
    class_id: int,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
):
    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

    if not file.filename.endswith((".csv", ".xlsx", ".xls")):
        raise BadRequestException("Only .csv and .xlsx files are supported")

    file_bytes = await file.read()

    if len(file_bytes) > MAX_FILE_SIZE:
        raise BadRequestException("File too large. Max size is 5MB")

    return await bulk_upload(
        session=session,
        file_bytes=file_bytes,
        filename=file.filename,
        class_id=class_id,
    )

