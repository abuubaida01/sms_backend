from pydantic import BaseModel
from typing import Optional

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