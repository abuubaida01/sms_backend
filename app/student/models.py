
from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
import sqlalchemy as sa 
from typing import TYPE_CHECKING, Optional
from app.db.base import Base, TimestampMixin
from app.common.enums import StudentGender
from datetime import date

if TYPE_CHECKING:
    from app.classroom.models import ClassRoom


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
    roll_number: Mapped[str]            = mapped_column(sa.String(50),  nullable=False)
    name:    Mapped[str]            = mapped_column(sa.String(255), nullable=False)
    dob:     Mapped[Optional[date]] = mapped_column(sa.Date, nullable=True)
    gender:  Mapped[StudentGender]  = mapped_column(sa.Enum(StudentGender), default=StudentGender.male)
    address: Mapped[Optional[str]]  = mapped_column(sa.String(255), nullable=True)

    classroom: Mapped[Optional["ClassRoom"]] = relationship("ClassRoom", back_populates="students")

