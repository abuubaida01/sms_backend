from pydantic import BaseModel, ConfigDict
from typing import Optional


class CreateClassRoom(BaseModel):
    school_id: int
    name: str

class UpdateClassRoom(BaseModel):
    name: Optional[str] = None

class AdminUserOut(BaseModel):
    id: int
    email: str
    fullname: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class ClassRoomOut(BaseModel):
    id: int
    school_id: int
    name: str
    model_config = ConfigDict(from_attributes=True)
    

