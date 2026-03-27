
from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
import sqlalchemy as sa 
from typing import List, TYPE_CHECKING
from app.db.base import Base, TimestampMixin
from app.teacher.models import teacher_class_association

if TYPE_CHECKING:
    from app.school.models import School
    from app.teacher.models import Teacher
    from app.student.models import Student


class ClassRoom(Base, TimestampMixin):
    __tablename__ = "classes"
    __table_args__ = (
        # Two classes in the same branch cannot share a name
        sa.UniqueConstraint("school_id", "name", name="uq_class_branch_name"),
    )

    id:        Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    school_id: Mapped[int] = mapped_column(sa.ForeignKey("schools.id", ondelete="CASCADE"))
    name:      Mapped[str] = mapped_column(sa.String(255), nullable=False)

    school:   Mapped["School"]  = relationship("School", back_populates="classes")
    students: Mapped[List["Student"]] = relationship("Student", back_populates="classroom")
    teachers: Mapped[List["Teacher"]] = relationship(
        "Teacher", secondary=teacher_class_association, back_populates="assigned_classes"
    )

