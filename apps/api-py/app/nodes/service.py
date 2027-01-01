from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated

from fastapi import Depends

from app.auth.models import User
from app.nodes.errors import DataRoomMissingError
from app.nodes.models import Node, get_utc_now
from app.nodes.repository import NodeRepository
from app.sharing.access import AccessibleNode, ViewerRole
from app.sharing.service import AccessService

DEFAULT_DATA_ROOM_NAME = "My Data Room"
ABANDONED_UPLOAD_AGE = timedelta(days=1)


@dataclass(frozen=True)
class NodeListing:
    nodes: Sequence[Node]
    viewer_role: ViewerRole


class NodeService:
    def __init__(
        self,
        repository: Annotated[NodeRepository, Depends()],
        access_service: Annotated[AccessService, Depends()],
    ) -> None:
        self.repository = repository
        self.access_service = access_service

    async def get_or_create_data_room(self, user_id: str) -> Node:
        data_room = await self.repository.find_root_node(user_id)
        if data_room is not None:
            return data_room

        await self.repository.create_root_node_if_missing(
            user_id, DEFAULT_DATA_ROOM_NAME
        )
        data_room = await self.repository.find_root_node(user_id)
        if data_room is None:
            raise DataRoomMissingError
        return data_room

    async def list_nodes(self, user: User, parent_id: str | None) -> NodeListing:
        if parent_id is None:
            data_room = await self.get_or_create_data_room(user.id)
            parent = AccessibleNode(data_room, ViewerRole.OWNER, [data_room.id])
        else:
            parent = await self.access_service.get_accessible_node(user, parent_id)

        await self.repository.delete_pending_uploads(
            parent.node.id, created_before=get_utc_now() - ABANDONED_UPLOAD_AGE
        )
        children = await self.repository.find_children(parent.node.id)
        return NodeListing(children, parent.viewer_role)

    async def get_breadcrumb(self, user: User, node_id: str) -> list[Node]:
        accessible = await self.access_service.get_accessible_node(user, node_id)
        nodes = await self.repository.find_nodes(accessible.breadcrumb_ids)
        nodes_by_id = {node.id: node for node in nodes}
        return [
            nodes_by_id[breadcrumb_id]
            for breadcrumb_id in accessible.breadcrumb_ids
            if breadcrumb_id in nodes_by_id
        ]
