from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Enum, Index, UniqueConstraint
from datetime import datetime, timezone, timedelta
from typing import TYPE_CHECKING, Optional, List
from app.db.base import Base, TimestampMixin
from app.common.enums import UserTypes, VerificationTokenType

if TYPE_CHECKING:
    from app.school.models import School, SchoolAdmin
    from app.classroom.models import Teacher


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id:              Mapped[int]  = mapped_column(primary_key=True, autoincrement=True)
    email:           Mapped[str]  = mapped_column(String(255), unique=True, nullable=False)
    fullname:        Mapped[str]  = mapped_column(String(255), nullable=True)
    hashed_password: Mapped[str]  = mapped_column(String(255), nullable=True)

    is_active:       Mapped[bool] = mapped_column(Boolean, default=False)
    is_admin:        Mapped[bool] = mapped_column(Boolean, default=False) # remove this
    is_verified:     Mapped[bool] = mapped_column(Boolean, default=False)
    
    google_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, unique=True)
    user_type: Mapped[UserTypes] = mapped_column(Enum(UserTypes), default=UserTypes.normal)

    refresh_tokens: Mapped[List["RefreshToken"]] = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")

    my_schools: Mapped[List["School"]] = relationship("School", back_populates="owner")
    admin: Mapped[List["SchoolAdmin"]] = relationship("SchoolAdmin", back_populates="user")
    teacher: Mapped[Optional["Teacher"]] = relationship("Teacher", back_populates="user")

    verification_tokens: Mapped[List["VerificationToken"]] = relationship(
        "VerificationToken",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class VerificationToken(Base):
    __tablename__ = "verification_tokens"

    __table_args__ = (
        UniqueConstraint("user_id", "token_type", name="uq_verification_user_type"),
        Index("ix_verification_user_type_token", "user_id", "token_type", "token"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False,)
    token_type: Mapped[VerificationTokenType] = mapped_column(Enum(VerificationTokenType), nullable=False,)
    token: Mapped[str] = mapped_column(String(6), nullable=False)

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc) + timedelta(days=1),
    )

    is_used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=lambda: datetime.now(timezone.utc),)
    user: Mapped["User"] = relationship("User", back_populates="verification_tokens")

    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) >= self.expires_at

    @property
    def is_valid(self) -> bool:
        """Single check to use in your auth service."""
        return not self.is_used and not self.is_expired

    def mark_used(self) -> None:
        self.is_used = True



class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    __table_args__ = (
        Index("ix_refresh_token_user_revoked", "user_id", "revoked"),
    )

    id:         Mapped[int]      = mapped_column(primary_key=True, autoincrement=True)
    user_id:    Mapped[int]      = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    token:      Mapped[str]      = mapped_column(String(512), unique=True, nullable=False)  # ← unique + longer
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked:    Mapped[bool]     = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="refresh_tokens")