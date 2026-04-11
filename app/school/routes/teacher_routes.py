from __future__ import annotations

from fastapi import APIRouter, Depends, status, Query, UploadFile, File, BackgroundTasks
from app.db.config import SessionDep
from app.common.deps import get_current_user, required_teacher
from app.school.schemas import teacher_schemas as sc
from app.school.services import teacher_services as sv
from app.common.exceptions import BadRequestException


router = APIRouter(prefix="/api/teacher", tags=["Teachers"])

@router.post("/make-user-teacher", status_code=status.HTTP_201_CREATED, response_model=sc.TeacherOut)
async def add_teacher(
    data: sc.MakeUserTeacher,
    session: SessionDep,
    user=Depends(get_current_user),
):
    return await sv.create(session, data)



@router.post("/add/{school_id}", response_model=sc.TeacherOut,status_code=status.HTTP_201_CREATED,)
async def register_teacher_user(
    school_id: int,
    payload: sc.CreateTeacher,
    session: SessionDep,
    current_user=Depends(get_current_user),
    ):

    new_user = await sv.create_user_without_password(session=session, data=payload, school_id=school_id)
    return new_user


@router.post("/bulk-upload", response_model=sc.BulkUploadResult)
async def bulk_upload(
    session: SessionDep,
    school_id: int,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    ):
    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

    if not file.filename.endswith((".csv", ".xlsx", ".xls")):
        raise BadRequestException("Only .csv and .xlsx files are supported")

    file_bytes = await file.read()

    if len(file_bytes) > MAX_FILE_SIZE:
        raise BadRequestException("File too large. Max size is 5MB")

    return await sv.bulk_upload_teachers(
        session=session,
        file_bytes=file_bytes,
        filename=file.filename,
        school_id=school_id,
    )


@router.get("/{id}", response_model=sc.TeacherOutV3)
async def get_teacher(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
    ):
    return await sv.retrieve_teacher_by_user_id(session, id)


@router.get("/list/{school_id}", response_model=list[sc.TeacherOutV2])
async def list_teachers(
    school_id: int,     
    session: SessionDep,
    user=Depends(get_current_user),
    limit: int = Query(default=5, ge=1, le=100),
    page: int = Query(default=1, ge=1),
    ):
    return await sv.list_by_school(session, school_id)


@router.patch("/{id}", response_model=sc.TeacherOut)
async def update_teacher(
    id: int, 
    session: SessionDep, 
    data: sc.UpdateTeacher,
    user=Depends(get_current_user)
    ): 
    return await sv.update_teacher_information(session, id, data)

@router.delete('/{id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_teacher(
    id: int, 
    session: SessionDep, 
    user=Depends(get_current_user)
    ): 
    return await sv.delete_one_teacher(session, id)


@router.post("/restore/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def restore_teacher(
    id: int,
    session: SessionDep,
    user=Depends(get_current_user),
    ):
    return await sv.restore_one_teacher(session, id)


@router.post('/send-token-to-teacher/', status_code=status.HTTP_200_OK)
async def send_token_to_teacher(session: SessionDep, data: sc.SendTokenToSeacher, background_tasks: BackgroundTasks): 
    return await sv.send_token_to_teacher_email_for_verification(session, data, background_tasks)


@router.post('/verify-teacher-token/', status_code=status.HTTP_200_OK)
async def verify_teacher_token(session: SessionDep, data: sc.VerifyToken): 
    return await sv.verify_teacher_email_verification_token(session=session, request=data)


@router.get('/list-teachers/class/{classroom_id}/school/{school_id}', response_model=list[sc.TeacherOutV2])
async def list_teachers_by_classroom(
    classroom_id: int,
    school_id: int,
    session: SessionDep,
    user=Depends(get_current_user),
    ):
    return await sv.get_teachers_by_classroom_and_school(session, classroom_id, school_id)

@router.get('/get-teacher-classrooms-data/{teacher_id}', response_model=sc.TeacherClassroomData)
async def get_teacher_classroom_student_data(
    session: SessionDep, 
    teacher_id: int, 
    user=Depends(required_teacher)
    ):
    return await sv.get_teacher_classroom_student_data(session, teacher_id)