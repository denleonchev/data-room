from typing import Annotated

from fastapi import Depends

from app.auth.models import User
from app.nodes.errors import NodeNotFoundError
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

    async def get_accessible_node(self, user: User, node_id: str) -> AccessibleNode:
        node = await self.node_repository.find_node(node_id)
        if node is None:
            raise NodeNotFoundError
        if node.owner_id == user.id:
            return AccessibleNode(node, ViewerRole.OWNER)

        has_access = await self.share_repository.has_restricted_share(
            [*node.ancestor_ids, node.id], user.email.strip().lower()
        )
        if not has_access:
            raise NodeNotFoundError
        return AccessibleNode(node, ViewerRole.VIEWER)
