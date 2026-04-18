
from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UniqueConstraint, Date, ForeignKey, Enum, String, DateTime
import sqlalchemy as sa 
from typing import List, TYPE_CHECKING, Optional
from datetime import date, datetime, timezone
from app.core.base import Base, TimestampMixin
from app.core.enums import StudentGender, AttendanceStatus

if TYPE_CHECKING:
    from app.school.models import School, SchoolTeacher
    from app.student.models import Student


class ClassRoom(Base, TimestampMixin):
    __tablename__ = "classes"
    __table_args__ = (
        sa.UniqueConstraint("school_id", "name", name="uq_class_branch_name"),
    )

    id:        Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    school_id: Mapped[int] = mapped_column(sa.ForeignKey("schools.id", ondelete="CASCADE"))
    name:      Mapped[str] = mapped_column(sa.String(255), nullable=False)

    school:   Mapped["School"]  = relationship("School", back_populates="classes")
    students: Mapped[List["Student"]] = relationship("Student", back_populates="classroom")
    teachers: Mapped[List["SchoolTeacher"]] = relationship(
        "SchoolTeacher",
        secondary="teacher_class_association",
        back_populates="assigned_classes"
    )
    

class Student(Base, TimestampMixin):
    """
    - Roll number must be unique within a class
    """

    __tablename__ = "students"
    __table_args__ = (
        sa.UniqueConstraint("class_id", "roll_number", name="uq_student_roll_class"),
    )

    id:       Mapped[int]            = mapped_column(primary_key=True, autoincrement=True)
    class_id: Mapped[Optional[int]]  = mapped_column(sa.ForeignKey("classes.id", ondelete="SET NULL"), nullable=True) 
    roll_number: Mapped[str]         = mapped_column(sa.String(50),  nullable=False)
    name:    Mapped[str]             = mapped_column(sa.String(255), nullable=False)
    dob:     Mapped[Optional[date]]  = mapped_column(sa.Date, nullable=True)
    gender:  Mapped[StudentGender]   = mapped_column(sa.Enum(StudentGender), default=StudentGender.male)
    address: Mapped[Optional[str]]   = mapped_column(sa.String(255), nullable=True)

    classroom: Mapped[Optional["ClassRoom"]] = relationship("ClassRoom", back_populates="students")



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

