from sqlalchemy.ext.asyncio import AsyncSession
from app.school.schemas.school_schemas import SchoolCreate
from app.school.repository import SchoolRepository
from app.school.exceptions import SchoolAlreadyExistsError
from app.school.models import School

async def create_new_school(session: AsyncSession, data: SchoolCreate, owner_id: int, slug: str):
    repo = SchoolRepository(session)
    
    existing = await repo.get_by_name_and_owner(data.name, owner_id)
    if existing: 
        raise SchoolAlreadyExistsError(name=data.name)
    
    new_school = School(
        name=data.name,
        location=data.location,
        owner_id=owner_id,
        slug=slug
    )
    
    return await repo.create(new_school)




