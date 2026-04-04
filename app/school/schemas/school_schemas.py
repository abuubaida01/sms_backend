from pydantic import BaseModel
from typing import Optional


# ---------------------------------------------------------------------------
# School
# ---------------------------------------------------------------------------
class SchoolBase(BaseModel):
    name: str
    location: str

class SchoolCreate(SchoolBase):
    owner_id: int

class SchoolList(SchoolBase):
    id: int
    class Config:
        from_attributes = True

class SchoolUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None


# ---------------------------------------------------------------------------
# SchoolAdmin
# ---------------------------------------------------------------------------

class AdminUserOut(BaseModel):
    id: int
    email: str
    fullname: Optional[str]

    class Config:
        from_attributes = True

class AdminCreate(BaseModel):
    user_id: int
    school_id: int

class AdminOut(BaseModel):
    id: int
    user_id: int
    school_id: int
    user: AdminUserOut 
    
    class Config:
        from_attributes = True