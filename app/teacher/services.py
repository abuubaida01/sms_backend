from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.teacher.models import Teacher, TeacherBranchAssignment
from app.teacher.schemas import CreateTeacher, MakeUserTeacher, TeacherOut
from app.common.exceptions import NotFoundException, ConflictException
from app.account.models import User
from app.common.enums import UserTypes

async def create(session: AsyncSession, data: MakeUserTeacher) -> Teacher:
    # 1. Check if teacher profile exists for this user
    stmt = select(Teacher).where(Teacher.user_id == data.user_id)
    result = await session.execute(stmt)
    teacher = result.scalar_one_or_none()

    # 2. Create teacher profile if it doesn't exist
    if not teacher:
        teacher = Teacher(user_id=data.user_id)
        session.add(teacher)
        # Flush to get teacher.id for the assignment
        await session.flush()

    # 3. Check if assignment already exists
    stmt_assignment = select(TeacherBranchAssignment).where(
        TeacherBranchAssignment.teacher_id == teacher.id,
        TeacherBranchAssignment.school_id == data.school_id,
    )
    existing_assignment = await session.execute(stmt_assignment)
    
    if existing_assignment.scalar_one_or_none():
        raise ConflictException("Teacher already assigned to this branch")

    # 4. Create branch assignment
    assignment = TeacherBranchAssignment(
        teacher_id=teacher.id,
        school_id=data.school_id,
    )
    session.add(assignment)
    
    # Final flush to ensure everything is in the DB
    await session.flush()
    
    # IMPORTANT: Eagerly load the user relationship so it's ready for FastAPI
    # This prevents the "MissingGreenlet" error you had earlier
    stmt_final = (
        select(Teacher)
        .where(Teacher.id == teacher.id)
        .options(selectinload(Teacher.user))
    )
    res = await session.execute(stmt_final)
    return res.scalar_one()

async def get_by_id(session: AsyncSession, id: int) -> Teacher:
    result = await session.execute(
        select(Teacher).where(Teacher.id == id)
    )
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise NotFoundException(f"Teacher {id} not found")
    return teacher

async def list_by_school(session: AsyncSession, school_id: int) -> list[TeacherOut]:
    stmt = (
        select(Teacher)
        .join(TeacherBranchAssignment)
        .where(TeacherBranchAssignment.school_id == school_id, Teacher.is_deleted == False) # noqa
        .options(selectinload(Teacher.user))
    )
    result = await session.execute(stmt)
    rsutls = list(result.scalars().all())
    print('\n 888rsutls', rsutls)

    return rsutls

async def delete_one_teacher(session: AsyncSession, obj_id: int) -> bool: 
    obj = await get_by_id(session=session, id=obj_id)
    obj.soft_delete()
    await session.flush()
    return True

async def restore_one_teacher(session: AsyncSession, obj_id: int) -> bool:

    obj = await get_by_id(session=session, id=obj_id)
    obj.restore()
    await session.flush()
    return True


async def create_user_without_password(
    session: AsyncSession,
    data: CreateTeacher,
    school_id: int
) -> Teacher: # Changed return type to Teacher to include everything
    
    # 1. Check email uniqueness first
    result = await session.execute(
        select(User).where(User.email == data.email)
    )
    if result.scalar_one_or_none():
        raise ConflictException("Email already registered")

    # 2. Create and Flush User FIRST to get an ID
    new_user = User(
        email=data.email,
        fullname=data.fullname, # Ensure this matches your Pydantic model field
        is_active=False,
        user_type=UserTypes.teacher,
    )
    session.add(new_user)
    await session.flush()  # Now new_user.id is populated

    # 3. Use the new ID to create Teacher and Assignment
    teacher_profile = await create(
        session=session,
        data=MakeUserTeacher(user_id=new_user.id, school_id=school_id),
    )
    
    return teacher_profile