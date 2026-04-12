from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.classroom.models import Attendance, AttendanceRecord
from app.classroom.schemas import attendance_schemas as sc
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


def _calculate_totals(records: list[sc.StudentRecordIn]) -> tuple[int, int]:
    presents = sum(1 for r in records if r.status == sc.AttendanceStatus.present)
    print("\n presents", presents)
    absents = len(records) - presents
    print("\n absent", absents)
    return presents, absents


async def bulk_create(session: AsyncSession, data: sc.AttendanceCreate, user_id: int) -> Attendance:
    """
        Create attendance session + all records in one transaction
        # 1. Verify classroom exists
        # 2. Check no duplicate session for this class+date
        # 3. Get teacher profile if user is a teacher (optional)
        # 4. Calculate totals
        # 5. Create session
        # 6. Bulk insert records
        # 7. Return with records eager loaded
    """

    await _get_classroom(session, data.class_id)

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

    teacher = await _get_teacher_by_user(session, user_id)

    presents, absents = _calculate_totals(data.records)

    attendance = Attendance(
        class_id=data.class_id,
        date=data.date,
        teacher_id=teacher.id if teacher else data.teacher_id,
        total_presents=presents,
        total_absents=absents,
    )
    session.add(attendance)
    
    # get attendance.id before inserting records
    await session.flush()  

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
