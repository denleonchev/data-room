from pydantic import Field

from app.nodes.models import FileStatus, NodeType
from app.schemas import ApiSchema, UtcDatetime
from app.sharing.access import ViewerRole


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
