
from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
import sqlalchemy as sa 
from typing import List, TYPE_CHECKING, Optional
from app.db.base import Base, TimestampMixin
from app.common.enums import StudentGender
from datetime import date

if TYPE_CHECKING:
    from app.account.models import User
    from app.classroom.models import Student
    from app.school.models import SchoolBranch


# ---------------------------------------------------------------------------
# Association Table
# ---------------------------------------------------------------------------
teacher_class_association = sa.Table(
    "teacher_class_association",
    Base.metadata,
    sa.Column("teacher_id", sa.ForeignKey("teachers.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("class_id",   sa.ForeignKey("classes.id",  ondelete="CASCADE"), primary_key=True),
)



class ClassRoom(Base, TimestampMixin):
    __tablename__ = "classes"
    __table_args__ = (
        # Two classes in the same branch cannot share a name
        sa.UniqueConstraint("branch_id", "name", name="uq_class_branch_name"),
    )

    id:        Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    branch_id: Mapped[int] = mapped_column(sa.ForeignKey("school_branches.id", ondelete="CASCADE"))
    name:      Mapped[str] = mapped_column(sa.String(255), nullable=False)

    branch:   Mapped["SchoolBranch"]  = relationship("SchoolBranch", back_populates="classes")
    students: Mapped[List["Student"]] = relationship("Student", back_populates="classroom")
    teachers: Mapped[List["Teacher"]] = relationship(
        "Teacher", secondary=teacher_class_association, back_populates="assigned_classes"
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
        sa.UniqueConstraint("teacher_id", "branch_id", name="uq_teacher_branch"),
    )

    id:         Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    teacher_id: Mapped[int] = mapped_column(sa.ForeignKey("teachers.id", ondelete="CASCADE"))
    branch_id:  Mapped[int] = mapped_column(sa.ForeignKey("school_branches.id", ondelete="CASCADE"))

    teacher: Mapped["Teacher"]      = relationship("Teacher", back_populates="branch_assignments")
    branch:  Mapped["SchoolBranch"] = relationship("SchoolBranch", back_populates="teacher_assignments")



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

