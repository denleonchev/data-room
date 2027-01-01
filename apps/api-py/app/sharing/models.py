from datetime import datetime
from enum import StrEnum

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.base import Base
from app.nodes.models import Node


class ShareMode(StrEnum):
    PUBLIC_LINK = "PUBLIC_LINK"
    RESTRICTED = "RESTRICTED"


class ShareRole(StrEnum):
    VIEWER = "VIEWER"


class Share(Base):
    __tablename__ = "share"

    id: Mapped[str] = mapped_column(primary_key=True)
    node_id: Mapped[str] = mapped_column("nodeId", ForeignKey(Node.id))
    mode: Mapped[ShareMode] = mapped_column(Enum(ShareMode, name="ShareMode"))
    role: Mapped[ShareRole] = mapped_column(Enum(ShareRole, name="ShareRole"))
    token: Mapped[str | None]
    grantee_email: Mapped[str | None] = mapped_column("granteeEmail")
    created_at: Mapped[datetime] = mapped_column("createdAt")
    updated_at: Mapped[datetime] = mapped_column("updatedAt")
