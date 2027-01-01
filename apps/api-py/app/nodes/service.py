import logging
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated

from fastapi import Depends
from sqlalchemy.exc import IntegrityError

from app.auth.models import User
from app.nodes.errors import (
    DataRoomMissingError,
    NodeMoveIntoOwnSubtreeError,
    NodeNameConflictError,
    NodeNotFoundError,
    RootNodeError,
    TreeTooDeepError,
)
from app.nodes.models import Node, NodeType, get_utc_now
from app.nodes.repository import NodeRepository
from app.nodes.stats import ChildStats, SubtreeStats
from app.sharing.access import AccessibleNode, ViewerRole
from app.sharing.service import AccessService
from app.storage.client import StorageClient
from app.storage.errors import StorageError

logger = logging.getLogger(__name__)

DEFAULT_DATA_ROOM_NAME = "My Data Room"
ABANDONED_UPLOAD_AGE = timedelta(days=1)
MAX_TREE_DEPTH = 32
NAME_CONSTRAINT = "node_parentId_name_key"


def is_name_conflict(error: IntegrityError) -> bool:
    cause = error.orig.__cause__ if error.orig else None
    return getattr(cause, "constraint_name", None) == NAME_CONSTRAINT


def check_depth_inside(folder: Node) -> None:
    if len(folder.ancestor_ids) + 1 > MAX_TREE_DEPTH:
        raise TreeTooDeepError


@contextmanager
def translate_name_conflict(name: str) -> Generator[None]:
    try:
        yield
    except IntegrityError as error:
        if is_name_conflict(error):
            raise NodeNameConflictError(name) from error
        raise


@dataclass(frozen=True)
class NodeListing:
    nodes: Sequence[Node]
    viewer_role: ViewerRole


class NodeService:
    def __init__(
        self,
        repository: Annotated[NodeRepository, Depends()],
        access_service: Annotated[AccessService, Depends()],
        storage_client: Annotated[StorageClient, Depends()],
    ) -> None:
        self.repository = repository
        self.access_service = access_service
        self.storage_client = storage_client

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

    async def get_accessible_parent(
        self, user: User, parent_id: str | None
    ) -> AccessibleNode:
        if parent_id is not None:
            return await self.access_service.get_accessible_node(user, parent_id)
        data_room = await self.get_or_create_data_room(user.id)
        return AccessibleNode(data_room, ViewerRole.OWNER, [data_room.id])

    async def list_nodes(self, user: User, parent_id: str | None) -> NodeListing:
        parent = await self.get_accessible_parent(user, parent_id)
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

    async def get_child_stats(
        self, user: User, parent_id: str | None
    ) -> list[ChildStats]:
        parent = await self.get_accessible_parent(user, parent_id)
        return await self.repository.get_child_stats(parent.node)

    async def get_subtree_stats(self, user: User, node_id: str) -> SubtreeStats:
        node = await self.access_service.get_owned_node(user, node_id)
        return await self.repository.get_subtree_stats(node)

    async def get_destination_folder(self, user: User, folder_id: str) -> Node:
        folder = await self.access_service.get_owned_node(user, folder_id)
        if folder.type == NodeType.FILE:
            raise NodeNotFoundError
        return folder

    async def create_folder(self, user: User, parent_id: str, name: str) -> Node:
        parent = await self.get_destination_folder(user, parent_id)
        check_depth_inside(parent)

        folder = Node(
            type=NodeType.FOLDER,
            name=name,
            owner_id=user.id,
            parent_id=parent.id,
            path=parent.subtree_prefix,
        )
        with translate_name_conflict(name):
            await self.repository.create_node(folder)
        return folder

    async def update_node(
        self, user: User, node_id: str, name: str | None, parent_id: str | None
    ) -> Node:
        node = await self.access_service.get_owned_node(user, node_id)
        if name is not None:
            with translate_name_conflict(name):
                await self.repository.rename_node(node, name)
        if parent_id is not None:
            await self.move_node(user, node, parent_id)
        return node

    async def move_node(self, user: User, node: Node, destination_id: str) -> None:
        if node.parent_id is None:
            raise RootNodeError("moved")
        if node.parent_id == destination_id:
            return

        destination = await self.get_destination_folder(user, destination_id)
        if destination.id == node.id or node.contains(destination):
            raise NodeMoveIntoOwnSubtreeError
        check_depth_inside(destination)

        with translate_name_conflict(node.name):
            await self.repository.move_node(node, destination)

    async def delete_node(self, user: User, node_id: str) -> None:
        node = await self.access_service.get_owned_node(user, node_id)
        if node.parent_id is None:
            raise RootNodeError("deleted")

        storage_keys = await self.find_storage_keys(node)
        await self.repository.delete_node(node)
        if storage_keys:
            await self.delete_stored_files(node_id, storage_keys)

    async def find_storage_keys(self, node: Node) -> Sequence[str]:
        if node.type == NodeType.FOLDER:
            return await self.repository.find_storage_keys_inside(node)
        return [node.storage_key] if node.storage_key else []

    async def delete_stored_files(
        self, node_id: str, storage_keys: Sequence[str]
    ) -> None:
        try:
            await self.storage_client.delete_objects(storage_keys)
        except StorageError as error:
            logger.warning("storage cleanup failed for node %s: %r", node_id, error)
