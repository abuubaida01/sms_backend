
from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
import sqlalchemy as sa 
from typing import List, TYPE_CHECKING
from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.account.models import User
    from app.classroom.models import ClassRoom
    from app.school.models import School
    from app.teacher.models import Teacher

teacher_class_association = sa.Table(
    "teacher_class_association",
    Base.metadata,
    sa.Column("teacher_id", sa.ForeignKey("teachers.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("class_id",   sa.ForeignKey("classes.id",  ondelete="CASCADE"), primary_key=True),
)


class Teacher(Base, TimestampMixin):
    __tablename__ = "teachers"
    __table_args__ = (
        sa.UniqueConstraint("user_id", name="uq_teacher_user_branch"),
    )

    id:      Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(sa.ForeignKey("users.id", ondelete="CASCADE"))
    
    user:     Mapped["User"]  = relationship("User", back_populates="teacher")
    assigned_classes: Mapped[List["ClassRoom"]]  = relationship(
        "ClassRoom", secondary=teacher_class_association, back_populates="teachers"
    )
    branch_assignments: Mapped[List["TeacherBranchAssignment"]] = relationship(
        "TeacherBranchAssignment", back_populates="teacher"
    )


# Separate table tracks WHICH branches a teacher belongs to
class TeacherBranchAssignment(Base, TimestampMixin):
    __tablename__ = "teacher_branch_assignments"
    __table_args__ = (
        sa.UniqueConstraint("teacher_id", "school_id", name="uq_teacher_branch"),
    )

    id:         Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    teacher_id: Mapped[int] = mapped_column(sa.ForeignKey("teachers.id", ondelete="CASCADE"))
    school_id:  Mapped[int] = mapped_column(sa.ForeignKey("schools.id", ondelete="CASCADE"))

    teacher: Mapped["Teacher"]      = relationship("Teacher", back_populates="branch_assignments")
    school:  Mapped["School"] = relationship("School", back_populates="teacher_assignments")
