from pydantic import BaseModel, EmailStr
from typing import Optional

class AdminUserOut(BaseModel):
    id: int
    email: str
    fullname: Optional[str]

    class Config:
        from_attributes = True


class MakeUserTeacher(BaseModel):
    user_id: int
    school_id: int   # which branch they're being assigned to
    
class CreateTeacher(BaseModel):
  email: EmailStr
  fullname: str


class TeacherOut(BaseModel):
    id: int
    user_id: int
    user: AdminUserOut

    class Config:
        from_attributes = True