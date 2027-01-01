from typing import Annotated

from fastapi import Depends

from app.auth.models import User
from app.nodes.errors import NodeNotFoundError
from app.nodes.models import Node
from app.nodes.repository import NodeRepository
from app.sharing.access import AccessibleNode, ViewerRole
from app.sharing.repository import ShareRepository


class AccessService:
    def __init__(
        self,
        node_repository: Annotated[NodeRepository, Depends()],
        share_repository: Annotated[ShareRepository, Depends()],
    ) -> None:
        self.node_repository = node_repository
        self.share_repository = share_repository

    async def get_owned_node(self, user: User, node_id: str) -> Node:
        node = await self.node_repository.find_node(node_id)
        if node is None or node.owner_id != user.id:
            raise NodeNotFoundError
        return node

    async def get_accessible_node(self, user: User, node_id: str) -> AccessibleNode:
        node = await self.node_repository.find_node(node_id)
        if node is None:
            raise NodeNotFoundError

        path_ids = [*node.ancestor_ids, node.id]
        if node.owner_id == user.id:
            return AccessibleNode(node, ViewerRole.OWNER, path_ids)

        shared_node_ids = await self.share_repository.find_shared_node_ids(
            path_ids, user.email.strip().lower()
        )
        if not shared_node_ids:
            raise NodeNotFoundError
        topmost_shared_index = min(map(path_ids.index, shared_node_ids))
        return AccessibleNode(node, ViewerRole.VIEWER, path_ids[topmost_shared_index:])
