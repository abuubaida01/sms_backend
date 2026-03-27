from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.teacher.models import Teacher, TeacherBranchAssignment
from app.teacher.schemas import CreateTeacher
from app.common.exceptions import NotFoundException, ConflictException


async def create(session: AsyncSession, data: CreateTeacher) -> Teacher:
    # 1. Check if user already has a teacher profile
    stmt = select(Teacher).where(Teacher.user_id == data.user_id)
    existing = await session.execute(stmt)
    teacher = existing.scalar_one_or_none()

    # 2. Create profile if doesn't exist
    if not teacher:
        teacher = Teacher(user_id=data.user_id)
        session.add(teacher)
        await session.flush()  # get teacher.id

    # 3. Check if already assigned to this branch
    existing_assignment = await session.execute(
        select(TeacherBranchAssignment).where(
            TeacherBranchAssignment.teacher_id == teacher.id,
            TeacherBranchAssignment.school_id == data.school_id,
        )
    )
    if existing_assignment.scalar_one_or_none():
        raise ConflictException("Teacher already assigned to this branch")

    # 4. Create branch assignment
    assignment = TeacherBranchAssignment(
        teacher_id=teacher.id,
        school_id=data.school_id,
    )
    session.add(assignment)
    await session.flush()
    await session.refresh(teacher)
    return teacher

async def get_by_id(session: AsyncSession, id: int) -> Teacher:
    result = await session.execute(
        select(Teacher).where(Teacher.id == id)
    )
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise NotFoundException(f"Teacher {id} not found")
    return teacher

async def list_by_school(session: AsyncSession, school_id: int) -> list[Teacher]:
    result = await session.execute(
        select(Teacher)
        .join(TeacherBranchAssignment, TeacherBranchAssignment.teacher_id == Teacher.id)
        .where(TeacherBranchAssignment.school_id == school_id).options(selectinload(Teacher.user))
    )
    return list(result.scalars().all())

