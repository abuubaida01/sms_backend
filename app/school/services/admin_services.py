from app.school.models import School, SchoolAdmin
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload
from app.school.schemas.admin_schemas import AdminCreate, AdminUserOut
from app.school.exceptions import NotFoundException, ConflictException
from typing import Optional


async def _verify_branch_owner(session: AsyncSession, school_id: int, owner_id: int) -> School:
    """Only school owner can assign admins to their branches"""
    result = await session.execute(
        select(School).where(School.id == school_id, owner_id == owner_id)
    )
    school = result.scalar_one_or_none()
    if not school:
        raise NotFoundException(name="School Not Found")
    return school
    

async def create(session: AsyncSession, data: AdminCreate, owner_id: int) -> SchoolAdmin:
    await _verify_branch_owner(session, data.school_id, owner_id)

    # UniqueConstraint handles this at DB level but give clean error
    existing = await session.execute(
        select(SchoolAdmin).where(
            SchoolAdmin.school_id == data.school_id,
            SchoolAdmin.user_id == data.user_id,
        )
    )
    if existing.scalar_one_or_none():
        raise ConflictException("User is already an admin of this branch")

    admin = SchoolAdmin(school_id=data.school_id, user_id=data.user_id)
    session.add(admin)
    await session.flush()
    await session.refresh(admin)
    return admin

async def list_by_school(session: AsyncSession, school_id: int, owner_id: int) -> list[AdminUserOut]:
    await _verify_branch_owner(session, school_id, owner_id)
    result = await session.execute(
        select(SchoolAdmin)
        .where(SchoolAdmin.school_id == school_id)
        .options(selectinload(SchoolAdmin.user))
    )
    admins = result.scalars().all()
    return admins
    

async def get_on_admin(session: AsyncSession, admin_id: int) -> AdminUserOut:
    result = await session.execute(
        select(SchoolAdmin)
        .where(SchoolAdmin.id == admin_id)
        .options(joinedload(SchoolAdmin.user)) 
    )
    admin = result.scalar_one_or_none()
    print('\n admin', admin)
    if not admin:
        raise NotFoundException(name="Admin")
    return AdminUserOut.model_validate(admin)

async def delete(session: AsyncSession, id: int, owner_id: int) -> None:
    result = await session.execute(
        select(SchoolAdmin).where(SchoolAdmin.id == id)
    )
    admin = result.scalar_one_or_none()
    if not admin:
        raise NotFoundException(name="Admin")
    await _verify_branch_owner(session, admin.school_id, owner_id)
    await session.delete(admin)
    await session.flush()


    