from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, ForeignKey, UniqueConstraint, Table, Column
from typing import List, TYPE_CHECKING
from app.core.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.account.models import User
    from app.classroom.models import ClassRoom
    from app.attendance.models import Attendance



class School(Base, TimestampMixin):
    __tablename__ = "schools"

    id:        Mapped[int] = mapped_column(primary_key=True, autoincrement=True) 
    name:      Mapped[str] = mapped_column(String(255), nullable=False)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    slug:     Mapped[str] = mapped_column(String(255), nullable=False, unique=True) 

    owner:    Mapped["User"] = relationship("User", back_populates="my_schools")
    admins:  Mapped[List["SchoolAdmin"]] = relationship("SchoolAdmin", back_populates="school")
    classes: Mapped[List["ClassRoom"]]  = relationship("ClassRoom",   back_populates="school")    
    school_teachers: Mapped[List["SchoolTeacher"]] = relationship(
        "SchoolTeacher", back_populates="school"
    )


class SchoolAdmin(Base, TimestampMixin):
    """
        Same user cannot be admin of the same branch twice
    """

    __tablename__ = "school_admins"
    __table_args__ = (
        UniqueConstraint("school_id", "user_id", name="uq_admin_branch_user"),
    )

    id:        Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"))
    user_id:   Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))

    school: Mapped["School"] = relationship("School", back_populates="admins")
    user:   Mapped["User"]   = relationship("User", back_populates="admin")




# Separate table tracks WHICH branches a teacher belongs to
class SchoolTeacher(Base, TimestampMixin):
    __tablename__ = "school_teachers"
    __table_args__ = (
        UniqueConstraint("user_id", "school_id", name="uq_teacher_branch"),
    )

    id:         Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    school_id:  Mapped[int] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"))

    school:  Mapped["School"] = relationship("School", back_populates="school_teachers")
    
    assigned_classes: Mapped[List["ClassRoom"]]  = relationship(
        "ClassRoom", secondary="teacher_class_association", back_populates="teachers"
    )

    user: Mapped["User"] = relationship("User", back_populates="school_teachers")

    attendance_sessions: Mapped[List["Attendance"]] = relationship("Attendance", back_populates="teacher")


teacher_class_association = Table(
    "teacher_class_association",
    Base.metadata,
    Column("school_teacher_id", ForeignKey("school_teachers.id", ondelete="CASCADE"), primary_key=True),
    Column("class_id",   ForeignKey("classes.id",  ondelete="CASCADE"), primary_key=True),
)