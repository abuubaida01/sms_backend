from fastapi import APIRouter, Depends, status, Query
from app.db.config import SessionDep
from app.common.deps import get_current_user
from app.classroom.schemas import attendance_schemas as sc
from app.classroom.services import attendance_services as ser
from datetime import date
from typing import Optional

router = APIRouter(prefix="/api/attendance", tags=["Attendance"])


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=sc.AttendanceOut)
async def mark_attendance(
    data: sc.AttendanceCreate,
    session: SessionDep,
    user=Depends(get_current_user),
):
    """Mark attendance for a class on a given date"""
    return await ser.create(session=session, data=data, user_id=user.id)


@router.get("/{attendance_id}", response_model=sc.AttendanceOut)
async def get_attendance_session(
    attendance_id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    """Get a single attendance session with all student records"""
    return await ser.get_by_id(session, attendance_id)


@router.get("/", response_model=list[sc.AttendanceSummaryOut])
async def list_attendance(
    class_id: int,
    session: SessionDep,
    user=Depends(get_current_user),
    from_date: Optional[date] = Query(default=None),
    to_date: Optional[date] = Query(default=None),
):
    """
    List all attendance sessions for a class.
    Optionally filter by date range: ?from_date=2026-01-01&to_date=2026-03-01
    """
    return await ser.list_by_class(
        session=session,
        class_id=class_id,
        from_date=from_date,
        to_date=to_date,
    )


@router.patch("/{attendance_id}", response_model=sc.AttendanceOut)
async def update_attendance(
    attendance_id: int,
    data: sc.AttendanceUpdate,
    session: SessionDep,
    user=Depends(get_current_user),
):
    """Replace all records in an attendance session and recalculate totals"""
    return await ser.update(
        session=session,
        attendance_id=attendance_id,
        data=data,
    )


@router.get("/student/{student_id}", response_model=list[sc.AttendanceRecordOut])
async def get_student_attendance(
    student_id: int,
    session: SessionDep,
    user=Depends(get_current_user),
    class_id: Optional[int] = Query(default=None),
):
    """
    Get all attendance records for a specific student.
    Optionally filter by class: ?class_id=1
    """
    return await ser.get_student_attendance(
        session=session,
        student_id=student_id,
        class_id=class_id,
    )


@router.delete("/{attendance_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attendance(
    attendance_id: int,
    session: SessionDep,
    user=Depends(get_current_user),
):
    """Delete an attendance session — cascades to all records"""
    await ser.delete(session, attendance_id)