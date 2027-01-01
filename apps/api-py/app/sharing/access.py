from dataclasses import dataclass
from enum import StrEnum

from app.nodes.models import Node


class ViewerRole(StrEnum):
    OWNER = "OWNER"
    VIEWER = "VIEWER"


@dataclass(frozen=True)
class AccessibleNode:
    node: Node
    viewer_role: ViewerRole
    breadcrumb_ids: list[str]
