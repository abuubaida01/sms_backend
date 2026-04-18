from pydantic import BaseModel, field_validator, ConfigDict
from app.core.enums import StudentGender
from datetime import date
from typing import Optional

class CreateStudent(BaseModel):
    class_id: int
    roll_number: str        # ← string not int, e.g. "SCH-101"
    name: str
    dob: Optional[date] = None
    gender: StudentGender = StudentGender.male
    address: Optional[str] = None

    @field_validator("roll_number")
    @classmethod
    def roll_number_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("roll_number cannot be blank")
        return v.strip()

class UpdateStudent(BaseModel):
    class_id: Optional[int] = None
    roll_number: Optional[str] = None
    name: Optional[str] = None
    dob: Optional[date] = None
    gender: Optional[StudentGender] = None
    address: Optional[str] = None

class ClassOut(BaseModel): 
    id: int 
    name: str

    model_config = ConfigDict(from_attributes=True)

class StudentOut(BaseModel):
    id: int
    roll_number: str
    name: str
    dob: Optional[date]
    gender: StudentGender
    address: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class RowError(BaseModel):
    row: int
    column: str
    error: str


class BulkUploadResult(BaseModel):
    total_rows: int
    success: bool
    errors: list[RowError]
    message: str