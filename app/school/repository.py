from app.school.models import School
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

class SchoolRepository: 
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_name_and_owner(self, name: str, owner_id: int) -> School | None: 
        stmt = select(School).where(School.name == name, School.owner_id == owner_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def create(self, school_obj: School) -> School:
        self.session.add(school_obj)
        await self.session.commit()
        await self.session.refresh(school_obj)
        return school_obj
    
    async def get_list_of_owner_schools(self, owner_id: int) -> list[School]:
        stmt = select(School).where(School.owner_id == owner_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    