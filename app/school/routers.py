from fastapi import APIRouter, status, Depends
import app.school.schemas as sc
from app.db.config import SessionDep
from app.school.services import create_new_school
from app.school.repository import SchoolRepository
from app.account.deps import get_current_user


router = APIRouter()

@router.post('/create-school', status_code=status.HTTP_201_CREATED)
async def create_school(
    data: sc.SchoolCreate, 
    session: SessionDep, 
    user = Depends(get_current_user)
): 
    new_school = await create_new_school(
        session=session, 
        data=data, 
        owner_id=user.id
    )
    return {"success": True, "results": new_school}


@router.get('/get-my-schools', status_code=status.HTTP_200_OK, response_model=list[sc.SchoolBase])
async def get_owner_schools(
    session: SessionDep, 
    user = Depends(get_current_user)
): 
    repo = SchoolRepository(session=session)
    print('\n ** user.id', user.id)

    data = await repo.get_list_of_owner_schools(owner_id=user.id)
    
    return data
    