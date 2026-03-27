from pydantic import BaseModel, field_validator, model_validator
from app.common.enums import AttendanceStatus
from datetime import date, datetime
from typing import Optional


# ---------------------------------------------------------------------------
# AttendanceRecord
# ---------------------------------------------------------------------------
class AttendanceRecordIn(BaseModel):
    student_id: int
    status: AttendanceStatus = AttendanceStatus.absent
    remarks: Optional[str] = None


class AttendanceRecordOut(BaseModel):
    id: int
    student_id: int
    status: AttendanceStatus
    remarks: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Attendance Session
# ---------------------------------------------------------------------------
class AttendanceCreate(BaseModel):
    class_id: int
    date: date
    records: list[AttendanceRecordIn]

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


class AttendanceUpdate(BaseModel):
    """Only allow updating individual record statuses after session is created"""
    records: list[AttendanceRecordIn]

    @model_validator(mode="after")
    def records_not_empty(self) -> "AttendanceUpdate":
        if not self.records:
            raise ValueError("Must provide at least one record to update")
        return self


class AttendanceOut(BaseModel):
    id: int
    class_id: int
    teacher_id: Optional[int]
    date: date
    total_presents: int
    total_absents: int
    records: list[AttendanceRecordOut]

    class Config:
        from_attributes = True


class AttendanceSummaryOut(BaseModel):
    """For list views — no records, just totals"""
    id: int
    class_id: int
    date: date
    total_presents: int
    total_absents: int

    class Config:
        from_attributes = True