from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from app.classroom.models import Attendance, AttendanceRecord
from app.classroom import schemas as sc
from app.classroom.models import ClassRoom
from app.school.models import SchoolTeacher
from app.common.exceptions import NotFoundException, ConflictException
from datetime import date


async def _get_classroom(session: AsyncSession, class_id: int) -> ClassRoom:
    result = await session.execute(
        select(ClassRoom).where(ClassRoom.id == class_id)
    )
    classroom = result.scalar_one_or_none()
    if not classroom:
        raise NotFoundException("Classroom not found")
    return classroom


async def _get_teacher_by_user(session: AsyncSession, user_id: int) -> SchoolTeacher | None:
    result = await session.execute(
        select(SchoolTeacher).where(SchoolTeacher.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def _get_session_with_records(session: AsyncSession, attendance_id: int) -> Attendance:
    result = await session.execute(
        select(Attendance)
        .where(Attendance.id == attendance_id)
        .options(selectinload(Attendance.records))  # eager load records in one query
    )
    attendance = result.scalar_one_or_none()
    if not attendance:
        raise NotFoundException("Attendance session not found")
    return attendance


def _calculate_totals(records: list[sc.AttendanceRecordIn]) -> tuple[int, int]:
    presents = sum(1 for r in records if r.status.value == "present")
    absents = len(records) - presents
    return presents, absents


async def create(session: AsyncSession, data: sc.AttendanceCreate, user_id: int) -> Attendance:
    # Create attendance session + all records in one transaction

    # 1. Verify classroom exists
    await _get_classroom(session, data.class_id)

    # 2. Check no duplicate session for this class+date
    existing = await session.execute(
        select(Attendance).where(
            Attendance.class_id == data.class_id,
            Attendance.date == data.date,
        )
    )
    if existing.scalar_one_or_none():
        raise ConflictException(
            f"Attendance already marked for class {data.class_id} on {data.date}"
        )

    # 3. Get teacher profile if user is a teacher (optional)
    teacher = await _get_teacher_by_user(session, user_id)

    # 4. Calculate totals
    presents, absents = _calculate_totals(data.records)

    # 5. Create session
    attendance = Attendance(
        class_id=data.class_id,
        date=data.date,
        teacher_id=teacher.id if teacher else None,
        total_presents=presents,
        total_absents=absents,
    )
    session.add(attendance)
    await session.flush()  # get attendance.id before inserting records

    # 6. Bulk insert records
    records = [
        AttendanceRecord(
            attendance_id=attendance.id,
            student_id=r.student_id,
            status=r.status,
            remarks=r.remarks,
        )
        for r in data.records
    ]
    session.add_all(records)
    await session.flush()

    # 7. Return with records eager loaded
    return await _get_session_with_records(session, attendance.id)


async def get_by_id(session: AsyncSession, attendance_id: int) -> Attendance:
    # Get single session with all records
    return await _get_session_with_records(session, attendance_id)


async def list_by_class(
    session: AsyncSession,
    class_id: int,
    from_date: date | None = None,
    to_date: date | None = None,
    ) -> list[Attendance]:
    # List sessions for a class — summary only, no records
    stmt = select(Attendance).where(Attendance.class_id == class_id)

    if from_date:
        stmt = stmt.where(Attendance.date >= from_date)
    if to_date:
        stmt = stmt.where(Attendance.date <= to_date)

    stmt = stmt.order_by(Attendance.date.desc())
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def update(session: AsyncSession, attendance_id: int, data: sc.AttendanceUpdate) -> Attendance:
    # Update — replace all records for an existing session
    attendance = await _get_session_with_records(session, attendance_id)

    # 1. Delete existing records
    await session.execute(
        delete(AttendanceRecord).where(
            AttendanceRecord.attendance_id == attendance_id
        )
    )

    # 2. Insert new records
    records = [
        AttendanceRecord(
            attendance_id=attendance_id,
            student_id=r.student_id,
            status=r.status,
            remarks=r.remarks,
        )
        for r in data.records
    ]
    session.add_all(records)

    # 3. Recalculate totals
    presents, absents = _calculate_totals(data.records)
    attendance.total_presents = presents
    attendance.total_absents = absents

    await session.flush()
    return await _get_session_with_records(session, attendance_id)


async def get_student_attendance(
    session: AsyncSession,
    student_id: int,
    class_id: int | None = None,
    ) -> list[AttendanceRecord]:
    # Get attendance for a specific student across all sessions

    stmt = (
        select(AttendanceRecord)
        .where(AttendanceRecord.student_id == student_id)
        .options(selectinload(AttendanceRecord.attendance))
    )
    if class_id:
        stmt = stmt.join(Attendance).where(Attendance.class_id == class_id)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def delete(session: AsyncSession, attendance_id: int) -> None:
    # Delete session — cascades to records via FK
    attendance = await _get_session_with_records(session, attendance_id)
    await session.delete(attendance)
    await session.flush()