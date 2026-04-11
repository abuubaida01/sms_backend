from pydantic import BaseModel
from typing import Optional

class UserOut(BaseModel):
    id: int
    email: str
    fullname: Optional[str]
    
    class Config:
        from_attributes = True

class AdminUserOut(BaseModel):
    id: int
    user: UserOut
    
    class Config:
        from_attributes = True

class AdminCreate(BaseModel):
    user_id: int
    school_id: int

class AdminOut(BaseModel):
    id: int
    user_id: int
    school_id: int
    user: UserOut 
    
    class Config:
        from_attributes = True