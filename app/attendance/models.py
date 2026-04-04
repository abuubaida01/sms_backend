from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, ForeignKey, Date, UniqueConstraint, DateTime, Enum
from datetime import datetime, date, timezone
from typing import List, Optional, TYPE_CHECKING
from app.db.base import Base, TimestampMixin
from app.common.enums import AttendanceStatus

if TYPE_CHECKING:
    from app.student.models import Student
    from app.classroom.models import ClassRoom
    from app.school.models import SchoolTeacher

class Attendance(Base, TimestampMixin):

    """
    - Attendance  (one session per class per day)
    - One attendance session per class per day — no duplicates
    # total_presents, total_absents for fast dashboard queries — updated on each record save

    """
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("date", "class_id", name="uq_attendance_date_class"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True) 
    date: Mapped[date] = mapped_column(Date, default=lambda: datetime.now(timezone.utc).date(), nullable=False)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id",   ondelete="CASCADE"))
    teacher_id: Mapped[Optional[int]] = mapped_column(ForeignKey("school_teachers.id",  ondelete="SET NULL"), nullable=True)
    total_presents: Mapped[int] = mapped_column(default=0)
    total_absents:  Mapped[int] = mapped_column(default=0)

    # Relationships
    records: Mapped[List["AttendanceRecord"]] = relationship("AttendanceRecord", back_populates="attendance")
    classroom: Mapped["ClassRoom"] = relationship("ClassRoom")
    teacher:   Mapped[Optional["SchoolTeacher"]] = relationship("SchoolTeacher", back_populates="attendance_sessions")


class AttendanceRecord(Base):
    """
    - No updated_at needed — records are immutable after submission
    - AttendanceRecord  (one row per student per session)
    - A student can only be marked once per attendance session
    """
    
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint("attendance_id", "student_id", name="uq_record_attendance_student"),
    )

    id:            Mapped[int]   = mapped_column(primary_key=True, autoincrement=True)
    attendance_id: Mapped[int]   = mapped_column(ForeignKey("attendance.id", ondelete="CASCADE"))
    student_id:    Mapped[int]   = mapped_column(ForeignKey("students.id",   ondelete="CASCADE"))
    status: Mapped[AttendanceStatus] = mapped_column(Enum(AttendanceStatus), default=AttendanceStatus.absent)
    remarks:       Mapped[Optional[str]]   = mapped_column(String(255), nullable=True)
    created_at:    Mapped[datetime]        = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    attendance: Mapped["Attendance"] = relationship("Attendance", back_populates="records")
    student:    Mapped["Student"]    = relationship("Student")

