from pydantic import BaseModel, field_validator, model_validator, ConfigDict
from app.core.enums import AttendanceStatus
from datetime import date, datetime
from typing import Optional

class StudentRecordIn(BaseModel): 
    student_id: int 
    status: AttendanceStatus = AttendanceStatus.absent
    remarks: Optional[str]

class AttendanceRecordOut(BaseModel):
    id: int
    student_id: int
    status: AttendanceStatus
    remarks: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AttendanceCreate(BaseModel):
    school_id: int
    teacher_id: int 
    class_id: int 
    date: date
    records: list[StudentRecordIn]

    @field_validator("date")
    @classmethod
    def date_not_in_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Attendance date cannot be in the future")
        return v

    @model_validator(mode="after")
    def records_not_empty(self) -> "AttendanceCreate":
        if not self.records:
            raise ValueError("Attendance must have at least one student record")
        # Check for duplicate student_ids in same submission
        ids = [r.student_id for r in self.records]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate student_id found in records")
        return self



class AttendanceOut(BaseModel):
    id: int
    class_id: int
    teacher_id: Optional[int]
    date: date
    total_presents: int
    total_absents: int
    records: list[AttendanceRecordOut]

    model_config = ConfigDict(from_attributes=True)



class AttendanceSummaryOut(BaseModel):
    """For list views — no records, just totals"""
    id: int
    class_id: int
    date: date
    total_presents: int
    total_absents: int

    model_config = ConfigDict(from_attributes=True)
