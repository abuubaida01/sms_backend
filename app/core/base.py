from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy import  DateTime, Boolean, text
from datetime import datetime, timezone
from typing import Optional


class TimestampMixin:

    is_deleted:  Mapped[bool]  = mapped_column(
        Boolean,
        default=False, 
        server_default=text("FALSE"),
    )

    deleted_at:  Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def soft_delete(self) -> None:
        """Call this instead of session.delete()"""
        self.is_deleted = True
        self.deleted_at = datetime.now(timezone.utc)

    def restore(self) -> None:
        """Undo a soft delete"""
        self.is_deleted = False
        self.deleted_at = None




class Base(AsyncAttrs, DeclarativeBase):
  pass