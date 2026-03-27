from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.school.models import School, SchoolAdmin
from app.classroom.models import ClassRoom
from app.student.models import Student
from app.teacher.models import TeacherBranchAssignment
from app.attendance.models import Attendance
from app.common.exceptions import NotFoundException, PermissionException


class AnalyticsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def _verify_school_access(self, school_id: int, user_id: int) -> School:
        """Allow both owner and school admin to view analytics"""
        result = await self.session.execute(
            select(School).where(School.id == school_id)
        )
        school = result.scalar_one_or_none()
        if not school:
            raise NotFoundException("School not found")

        # Check if owner
        if school.owner_id == user_id:
            return school

        # Check if school admin
        admin_result = await self.session.execute(
            select(SchoolAdmin).where(
                SchoolAdmin.school_id == school_id,
                SchoolAdmin.user_id == user_id,
            )
        )
        if not admin_result.scalar_one_or_none():
            raise PermissionException("You do not have access to this school")

        return school

    async def get_school_dashboard(self, school_id: int, user_id: int) -> dict:
        await self._verify_school_access(school_id, user_id)

        # Run all counts in parallel — one query each, all lightweight
        branches      = await self._count_branches(school_id)
        teachers      = await self._count_teachers(school_id)
        students      = await self._count_students(school_id)
        admins        = await self._count_admins(school_id)
        classrooms    = await self._count_classrooms(school_id)
        attendance    = await self._get_attendance_summary(school_id)

        return {
            "school_id":   school_id,
            "branches":    branches,
            "classrooms":  classrooms,
            "teachers":    teachers,
            "students":    students,
            "admins":      admins,
            "attendance":  attendance,
        }

    # -----------------------------------------------------------------------
    # Individual count queries — each is a single aggregation query
    # -----------------------------------------------------------------------
    async def _count_branches(self, school_id: int) -> int:
        result = await self.session.execute(
            select(func.count(School.id))
            .where(School.id == school_id)
        )
        return result.scalar_one()

    async def _count_teachers(self, school_id: int) -> int:
        result = await self.session.execute(
            select(func.count(func.distinct(TeacherBranchAssignment.teacher_id)))
            .join(School, School.id == TeacherBranchAssignment.school_id)
            .where(School.id == school_id)
        )
        return result.scalar_one()

    async def _count_students(self, school_id: int) -> int:
        result = await self.session.execute(
            select(func.count(Student.id))
            .join(ClassRoom, ClassRoom.id == Student.class_id)
            .join(School, School.id == ClassRoom.school_id)
            .where(School.id == school_id)
        )
        return result.scalar_one()

    async def _count_admins(self, school_id: int) -> int:
        result = await self.session.execute(
            select(func.count(SchoolAdmin.id))
            .where(SchoolAdmin.school_id == school_id)
        )
        return result.scalar_one()

    async def _count_classrooms(self, school_id: int) -> int:
        result = await self.session.execute(
            select(func.count(ClassRoom.id))
            .join(School, School.id == ClassRoom.school_id)
            .where(School.id == school_id)
        )
        return result.scalar_one()

    async def _get_attendance_summary(self, school_id: int) -> dict:
        """Total presents and absents across all classes in this school"""
        result = await self.session.execute(
            select(
                func.sum(Attendance.total_presents).label("total_presents"),
                func.sum(Attendance.total_absents).label("total_absents"),
                func.count(func.distinct(Attendance.id)).label("total_sessions"),
            )
            .join(ClassRoom, ClassRoom.id == Attendance.class_id)
            .join(School, School.id == ClassRoom.school_id)
            .where(School.id == school_id)
        )
        row = result.one()
        total_presents = row.total_presents or 0
        total_absents  = row.total_absents  or 0
        total          = total_presents + total_absents

        return {
            "total_sessions":       row.total_sessions or 0,
            "total_presents":       total_presents,
            "total_absents":        total_absents,
            "overall_attendance_%": round((total_presents / total * 100), 1) if total else 0,
        }