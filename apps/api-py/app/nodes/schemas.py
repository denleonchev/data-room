from typing import Annotated

from pydantic import Field, StringConstraints

from app.nodes.models import FileStatus, NodeType
from app.schemas import ApiSchema, UtcDatetime
from app.sharing.access import ViewerRole

NodeName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=255,
        pattern=r"^[^/\x00-\x1f\x7f]+$",
    ),
]


class NodeDto(ApiSchema):
    id: str
    type: NodeType
    name: str
    parent_id: str | None
    size: int | None
    mime_type: str | None
    status: FileStatus | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class CreateFolderDto(ApiSchema):
    parent_id: str = Field(min_length=1)
    name: NodeName


class UpdateNodeDto(ApiSchema):
    name: NodeName


class ListNodesQueryDto(ApiSchema):
    parent_id: str | None = Field(default=None, min_length=1)


class ListNodesResponseDto(ApiSchema):
    nodes: list[NodeDto]
    viewer_role: ViewerRole


class BreadcrumbDto(ApiSchema):
    id: str
    name: str


class ChildStatsDto(ApiSchema):
    id: str
    folders: int
    files: int
    bytes: int


class SubtreeStatsDto(ApiSchema):
    folders: int
    files: int
