from pydantic import BaseModel, ConfigDict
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
    model_config = ConfigDict(from_attributes=True)

class SchoolUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None

