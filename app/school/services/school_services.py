from app.school.models import School, SchoolAdmin
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload
from app.school.schemas.school_schemas import SchoolUpdate
from app.school.exceptions import NotFoundException, PermissionException, ConflictException
from app.school.schemas.admin_schemas import AdminCreate, AdminUserOut
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.school.schemas.school_schemas import SchoolCreate
from app.school.exceptions import SchoolAlreadyExistsError
from app.school.models import School


async def create_new_school(session: AsyncSession, data: SchoolCreate, owner_id: int, slug: str):
    
    existing = await get_by_name_and_owner(session, data.name, owner_id)
    if existing: 
        raise SchoolAlreadyExistsError(name=data.name)
    
    new_school = School(
        name=data.name,
        location=data.location,
        owner_id=owner_id,
        slug=slug
    )
    
    return await create(session, new_school)


async def get_by_name_and_owner(session: AsyncSession, name: str, owner_id: int) -> School | None:
    stmt = select(School).where(School.name == name, School.owner_id == owner_id)
    result = await session.execute(stmt)
    return result.scalars().first()

async def create(session: AsyncSession, school_obj: School) -> School:
    session.add(school_obj)
    await session.flush()
    await session.refresh(school_obj)
    return school_obj

async def get_list_of_owner_schools(session: AsyncSession, owner_id: int) -> list[School]:
    stmt = select(School).where(School.owner_id == owner_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())

async def get_by_id(session: AsyncSession, id: int) -> School:
    stmt = select(School).where(School.id == id)
    result = await session.execute(stmt)
    school = result.scalar_one_or_none()
    if not school:
        raise NotFoundException(name="School")
    return school

async def update_school(session: AsyncSession, id: int, data: SchoolUpdate, owner_id: int) -> School:
    school = await get_by_id(id)
    if school.owner_id != owner_id:
        raise PermissionException("You do not have permission to update this school")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(school, field, value)
    await session.flush()
    await session.refresh(school)
    return school

