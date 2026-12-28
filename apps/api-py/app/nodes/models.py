from datetime import datetime
from enum import StrEnum

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.auth.models import User
from app.base import Base


class NodeType(StrEnum):
    FOLDER = "FOLDER"
    FILE = "FILE"


class FileStatus(StrEnum):
    PENDING = "PENDING"
    READY = "READY"


class Node(Base):
    __tablename__ = "node"

    id: Mapped[str] = mapped_column(primary_key=True)
    type: Mapped[NodeType] = mapped_column(Enum(NodeType, name="NodeType"))
    name: Mapped[str]
    owner_id: Mapped[str] = mapped_column("ownerId", ForeignKey(User.id))
    parent_id: Mapped[str | None] = mapped_column("parentId", ForeignKey("node.id"))
    path: Mapped[str]
    size: Mapped[int | None]
    mime_type: Mapped[str | None] = mapped_column("mimeType")
    storage_key: Mapped[str | None] = mapped_column("storageKey")
    status: Mapped[FileStatus | None] = mapped_column(
        Enum(FileStatus, name="FileStatus")
    )
    created_at: Mapped[datetime] = mapped_column("createdAt")
    updated_at: Mapped[datetime] = mapped_column("updatedAt")
