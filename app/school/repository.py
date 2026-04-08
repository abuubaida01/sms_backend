from app.school.models import School, SchoolAdmin
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload
from app.school.schemas.school_schemas import SchoolUpdate
from app.school.schemas.admin_schemas import AdminCreate
from app.school.exceptions import NotFoundException, PermissionException, ConflictException
from typing import Optional


class SchoolRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_name_and_owner(self, name: str, owner_id: int) -> School | None:
        stmt = select(School).where(School.name == name, School.owner_id == owner_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def create(self, school_obj: School) -> School:
        self.session.add(school_obj)
        await self.session.flush()
        await self.session.refresh(school_obj)
        return school_obj

    async def get_list_of_owner_schools(self, owner_id: int) -> list[School]:
        stmt = select(School).where(School.owner_id == owner_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, id: int) -> School:
        stmt = select(School).where(School.id == id)
        result = await self.session.execute(stmt)
        school = result.scalar_one_or_none()
        if not school:
            raise NotFoundException(name="School")
        return school

    async def update_school(self, id: int, data: SchoolUpdate, owner_id: int) -> School:
        school = await self.get_by_id(id)
        if school.owner_id != owner_id:
            raise PermissionException("You do not have permission to update this school")
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(school, field, value)
        await self.session.flush()
        await self.session.refresh(school)
        return school

class AdminRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def _verify_branch_owner(self, school_id: int, owner_id: int) -> School:
        """Only school owner can assign admins to their branches"""
        result = await self.session.execute(
            select(School).where(School.id == school_id, owner_id == owner_id)
        )
        school = result.scalar_one_or_none()
        if not school:
            raise NotFoundException(name="School")
        return school
        

    async def create(self, data: AdminCreate, owner_id: int) -> SchoolAdmin:
        await self._verify_branch_owner(data.school_id, owner_id)

        # UniqueConstraint handles this at DB level but give clean error
        existing = await self.session.execute(
            select(SchoolAdmin).where(
                SchoolAdmin.school_id == data.school_id,
                SchoolAdmin.user_id == data.user_id,
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictException("User is already an admin of this branch")

        admin = SchoolAdmin(school_id=data.school_id, user_id=data.user_id)
        self.session.add(admin)
        await self.session.flush()
        await self.session.refresh(admin)
        return admin

    async def list_by_school(self, school_id: int, owner_id: int) -> list[SchoolAdmin]:
        await self._verify_branch_owner(school_id, owner_id)
        result = await self.session.execute(
            select(SchoolAdmin).where(SchoolAdmin.school_id == school_id).options(selectinload(SchoolAdmin.user))
        )
        return list(result.scalars().all())

    async def get_on_admin(self, admin_id: int) -> Optional[SchoolAdmin]:
        result = await self.session.execute(
            select(SchoolAdmin)
            .where(SchoolAdmin.id == admin_id)
            .options(joinedload(SchoolAdmin.user)) 
        )
        return result.scalar_one_or_none()

    async def delete(self, id: int, owner_id: int) -> None:
        result = await self.session.execute(
            select(SchoolAdmin).where(SchoolAdmin.id == id)
        )
        admin = result.scalar_one_or_none()
        if not admin:
            raise NotFoundException(name="Admin")
        await self._verify_branch_owner(admin.school_id, owner_id)
        await self.session.delete(admin)
        await self.session.flush()