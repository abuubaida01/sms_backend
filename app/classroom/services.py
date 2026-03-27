from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.classroom.models import  ClassRoom
from app.classroom.schemas import CreateClassRoom, UpdateClassRoom
from app.common.exceptions import NotFoundException

class ClassRoomRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: CreateClassRoom) -> ClassRoom:
        classroom = ClassRoom(school_id=data.school_id, name=data.name)
        self.session.add(classroom)
        await self.session.flush()
        await self.session.refresh(classroom)
        return classroom

    async def get_by_id(self, id: int) -> ClassRoom:
        result = await self.session.execute(
            select(ClassRoom).where(ClassRoom.id == id)
        )
        classroom = result.scalar_one_or_none()
        if not classroom:
            raise NotFoundException(f"Classroom {id} not found")
        return classroom

    async def list_by_school(self, school_id: int) -> list[ClassRoom]:
        result = await self.session.execute(
            select(ClassRoom).where(ClassRoom.school_id == school_id)
        )
        return list(result.scalars().all())

    async def update(self, id: int, data: UpdateClassRoom) -> ClassRoom:
        classroom = await self.get_by_id(id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(classroom, field, value)
        await self.session.flush()
        await self.session.refresh(classroom)
        return classroom
