from app.nodes.models import FileStatus, NodeType
from app.schemas import ApiSchema, UtcDatetime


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
