from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, ForeignKey, UniqueConstraint
from typing import List, TYPE_CHECKING
from app.db.base import Base, TimestampMixin

# if TYPE_CHECKING:
from app.account.models import User
from app.classroom.models import ClassRoom, TeacherBranchAssignment

class School(Base, TimestampMixin):
    __tablename__ = "schools"

    id:       Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name:     Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))

    owner:    Mapped["User"] = relationship("User", back_populates="my_schools")
    branches: Mapped[List["SchoolBranch"]] = relationship("SchoolBranch", back_populates="school")


class SchoolBranch(Base, TimestampMixin):
    __tablename__ = "school_branches"

    id:        Mapped[int] = mapped_column(primary_key=True, autoincrement=True) 
    name:      Mapped[str] = mapped_column(String(255), nullable=False)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"))

    school:  Mapped["School"]           = relationship("School", back_populates="branches")
    admins:  Mapped[List["SchoolAdmin"]] = relationship("SchoolAdmin", back_populates="branch")
    classes: Mapped[List["ClassRoom"]]  = relationship("ClassRoom",   back_populates="branch")    
    teacher_assignments: Mapped[List["TeacherBranchAssignment"]] = relationship(
        "TeacherBranchAssignment", back_populates="branch"
    )

class SchoolAdmin(Base, TimestampMixin):
    """
        Same user cannot be admin of the same branch twice
    """

    __tablename__ = "school_admins"
    __table_args__ = (
        UniqueConstraint("branch_id", "user_id", name="uq_admin_branch_user"),
    )

    id:        Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("school_branches.id", ondelete="CASCADE"))
    user_id:   Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))

    branch: Mapped["SchoolBranch"] = relationship("SchoolBranch", back_populates="admins")
    user:   Mapped["User"]         = relationship("User", back_populates="admin")