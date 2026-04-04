from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from app.attendance.models import Attendance, AttendanceRecord
from app.attendance import schemas as sc
from app.classroom.models import ClassRoom
from app.school.models import SchoolTeacher
from app.common.exceptions import NotFoundException, ConflictException
from datetime import date


class AttendanceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------
    async def _get_classroom(self, class_id: int) -> ClassRoom:
        result = await self.session.execute(
            select(ClassRoom).where(ClassRoom.id == class_id)
        )
        classroom = result.scalar_one_or_none()
        if not classroom:
            raise NotFoundException("Classroom not found")
        return classroom

    async def _get_teacher_by_user(self, user_id: int) -> SchoolTeacher | None:
        result = await self.session.execute(
            select(SchoolTeacher).where(SchoolTeacher.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def _get_session_with_records(self, attendance_id: int) -> Attendance:
        result = await self.session.execute(
            select(Attendance)
            .where(Attendance.id == attendance_id)
            .options(selectinload(Attendance.records))  # eager load records in one query
        )
        attendance = result.scalar_one_or_none()
        if not attendance:
            raise NotFoundException("Attendance session not found")
        return attendance

    def _calculate_totals(self, records: list[sc.AttendanceRecordIn]) -> tuple[int, int]:
        presents = sum(1 for r in records if r.status.value == "present")
        absents = len(records) - presents
        return presents, absents

    # -----------------------------------------------------------------------
    # Create attendance session + all records in one transaction
    # -----------------------------------------------------------------------
    async def create(self, data: sc.AttendanceCreate, user_id: int) -> Attendance:
        # 1. Verify classroom exists
        await self._get_classroom(data.class_id)

        # 2. Check no duplicate session for this class+date
        existing = await self.session.execute(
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
        teacher = await self._get_teacher_by_user(user_id)

        # 4. Calculate totals
        presents, absents = self._calculate_totals(data.records)

        # 5. Create session
        attendance = Attendance(
            class_id=data.class_id,
            date=data.date,
            teacher_id=teacher.id if teacher else None,
            total_presents=presents,
            total_absents=absents,
        )
        self.session.add(attendance)
        await self.session.flush()  # get attendance.id before inserting records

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
        self.session.add_all(records)
        await self.session.flush()

        # 7. Return with records eager loaded
        return await self._get_session_with_records(attendance.id)

    # -----------------------------------------------------------------------
    # Get single session with all records
    # -----------------------------------------------------------------------
    async def get_by_id(self, attendance_id: int) -> Attendance:
        return await self._get_session_with_records(attendance_id)

    # -----------------------------------------------------------------------
    # List sessions for a class — summary only, no records
    # -----------------------------------------------------------------------
    async def list_by_class(
        self,
        class_id: int,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> list[Attendance]:
        stmt = select(Attendance).where(Attendance.class_id == class_id)

        if from_date:
            stmt = stmt.where(Attendance.date >= from_date)
        if to_date:
            stmt = stmt.where(Attendance.date <= to_date)

        stmt = stmt.order_by(Attendance.date.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # -----------------------------------------------------------------------
    # Update — replace all records for an existing session
    # -----------------------------------------------------------------------
    async def update(self, attendance_id: int, data: sc.AttendanceUpdate) -> Attendance:
        attendance = await self._get_session_with_records(attendance_id)

        # 1. Delete existing records
        await self.session.execute(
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
        self.session.add_all(records)

        # 3. Recalculate totals
        presents, absents = self._calculate_totals(data.records)
        attendance.total_presents = presents
        attendance.total_absents = absents

        await self.session.flush()
        return await self._get_session_with_records(attendance_id)

    # -----------------------------------------------------------------------
    # Get attendance for a specific student across all sessions
    # -----------------------------------------------------------------------
    async def get_student_attendance(
        self,
        student_id: int,
        class_id: int | None = None,
    ) -> list[AttendanceRecord]:
        stmt = (
            select(AttendanceRecord)
            .where(AttendanceRecord.student_id == student_id)
            .options(selectinload(AttendanceRecord.attendance))
        )
        if class_id:
            stmt = stmt.join(Attendance).where(Attendance.class_id == class_id)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # -----------------------------------------------------------------------
    # Delete session — cascades to records via FK
    # -----------------------------------------------------------------------
    async def delete(self, attendance_id: int) -> None:
        attendance = await self._get_session_with_records(attendance_id)
        await self.session.delete(attendance)
        await self.session.flush()