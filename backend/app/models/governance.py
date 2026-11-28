from enum import StrEnum, auto
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ActionStatus(StrEnum):
    PENDING = auto()
    APPROVED = auto()
    REJECTED = auto()
    EXECUTED = auto()
    EXPIRED = auto()


class PendingActions(Base):
    __tablename__ = "pending_actions"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    action_type: Mapped[str] = mapped_column(String)
    args_json: Mapped[dict] = mapped_column(JSONB)
    preview_text: Mapped[str] = mapped_column(String)
    expires_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )
    executed_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[ActionStatus] = mapped_column(
        Enum(ActionStatus, native_enum=False), default=ActionStatus.PENDING
    )


class AuditLogs(Base):
    __tablename__ = "audit_logs"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    event_type: Mapped[str] = mapped_column(String)
    resource_type: Mapped[str | None] = mapped_column(String)
    resource_id: Mapped[str | None] = mapped_column(String)
    details_json: Mapped[dict] = mapped_column(JSONB)
    trace_id: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )
