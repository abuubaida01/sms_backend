from pydantic import BaseModel, field_validator
from app.common.enums import StudentGender
from datetime import date
from typing import Optional

class AdminUserOut(BaseModel):
    id: int
    email: str
    fullname: Optional[str]

    class Config:
        from_attributes = True


class CreateTeacher(BaseModel):
    user_id: int
    school_id: int   # which branch they're being assigned to

class TeacherOut(BaseModel):
    id: int
    user_id: int
    user: AdminUserOut
    class Config:
        from_attributes = True