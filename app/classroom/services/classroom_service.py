from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.classroom.models import  ClassRoom
from app.classroom.schemas.classroom_schema import CreateClassRoom, UpdateClassRoom
from app.common.exceptions import NotFoundException

async def create(session: AsyncSession, data: CreateClassRoom) -> ClassRoom:
    classroom = ClassRoom(school_id=data.school_id, name=data.name)
    session.add(classroom)
    await session.flush()
    await session.refresh(classroom)
    return classroom


async def get_by_id(session: AsyncSession, id: int) -> ClassRoom:
    result = await session.execute(
        select(ClassRoom).where(ClassRoom.id == id)
    )
    classroom = result.scalar_one_or_none()
    if not classroom:
        raise NotFoundException(f"Classroom {id} not found")
    return classroom

async def list_by_school(session: AsyncSession, school_id: int) -> list[ClassRoom]:
    result = await session.execute(
        select(ClassRoom).where(ClassRoom.school_id == school_id, ClassRoom.is_deleted == False) # noqa
    )
    return list(result.scalars().all())

async def update(session: AsyncSession, id: int, data: UpdateClassRoom) -> ClassRoom:
    classroom = await get_by_id(id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(classroom, field, value)
    await session.flush()
    await session.refresh(classroom)
    return classroom

async def delete_my_classroom(session: AsyncSession, obj_id: int) -> bool: 
    obj = await get_by_id(session=session, id=obj_id)
    obj.soft_delete()
    await session.flush()
    return True

async def restore_my_classroom(session: AsyncSession, obj_id: int) -> bool:
    obj = await get_by_id(session=session, id=obj_id)
    obj.restore()
    await session.flush()
    return True