from pydantic import BaseModel, ConfigDict
from typing import Optional

class UserOut(BaseModel):
    id: int
    email: str
    fullname: Optional[str]
    
    model_config = ConfigDict(from_attributes=True)

class AdminUserOut(BaseModel):
    id: int
    user: UserOut
    
    model_config = ConfigDict(from_attributes=True)

class AdminCreate(BaseModel):
    user_id: int
    school_id: int

class AdminOut(BaseModel):
    id: int
    user_id: int
    school_id: int
    user: UserOut 
    
    model_config = ConfigDict(from_attributes=True)