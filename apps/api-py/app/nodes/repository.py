from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.db import SessionDep
from app.nodes.models import FileStatus, Node, NodeType
from app.nodes.stats import ChildStats, SubtreeStats

ROOT_PATH = "/"

folder_count = func.count().filter(Node.type == NodeType.FOLDER)
file_count = func.count().filter(Node.type == NodeType.FILE)


class NodeRepository:
    def __init__(self, db_session: SessionDep) -> None:
        self.db_session = db_session

    async def find_node(self, node_id: str) -> Node | None:
        return await self.db_session.get(Node, node_id)

    async def find_nodes(self, node_ids: Sequence[str]) -> Sequence[Node]:
        nodes = await self.db_session.scalars(select(Node).where(Node.id.in_(node_ids)))
        return nodes.all()

    async def find_root_node(self, owner_id: str) -> Node | None:
        return await self.db_session.scalar(
            select(Node).where(Node.owner_id == owner_id, Node.parent_id.is_(None))
        )

    async def create_root_node_if_missing(self, owner_id: str, name: str) -> None:
        await self.db_session.execute(
            insert(Node)
            .values(type=NodeType.FOLDER, name=name, owner_id=owner_id, path=ROOT_PATH)
            .on_conflict_do_nothing(
                index_elements=[Node.owner_id], index_where=Node.parent_id.is_(None)
            )
        )
        await self.db_session.commit()

    async def create_node(self, node: Node) -> None:
        self.db_session.add(node)
        await self.db_session.commit()

    async def rename_node(self, node: Node, name: str) -> None:
        node.name = name
        await self.db_session.commit()

    async def move_node(self, node: Node, destination: Node) -> None:
        old_prefix = node.subtree_prefix
        node.parent_id = destination.id
        node.path = destination.subtree_prefix
        await self.db_session.execute(
            update(Node)
            .where(Node.path.like(f"{old_prefix}%"))
            .values(
                path=func.concat(
                    node.subtree_prefix, func.substr(Node.path, len(old_prefix) + 1)
                ),
                updated_at=Node.updated_at,
            )
            .execution_options(synchronize_session=False)
        )
        await self.db_session.commit()

    async def delete_node(self, node: Node) -> None:
        await self.db_session.delete(node)
        await self.db_session.commit()

    async def find_storage_keys_inside(self, folder: Node) -> Sequence[str]:
        storage_keys = await self.db_session.scalars(
            select(Node.storage_key).where(
                Node.path.like(f"{folder.subtree_prefix}%"),
                Node.storage_key.is_not(None),
            )
        )
        return [storage_key for storage_key in storage_keys if storage_key]

    async def find_children(self, parent_id: str) -> Sequence[Node]:
        children = await self.db_session.scalars(
            select(Node)
            .where(Node.parent_id == parent_id)
            .order_by(Node.type, Node.name)
        )
        return children.all()

    async def delete_pending_uploads(
        self, parent_id: str, created_before: datetime
    ) -> None:
        await self.db_session.execute(
            delete(Node).where(
                Node.parent_id == parent_id,
                Node.type == NodeType.FILE,
                Node.status == FileStatus.PENDING,
                Node.created_at < created_before,
            )
        )
        await self.db_session.commit()

    async def get_subtree_stats(self, node: Node) -> SubtreeStats:
        result = await self.db_session.execute(
            select(folder_count, file_count).where(
                Node.path.like(f"{node.subtree_prefix}%")
            )
        )
        folders, files = result.one()
        return SubtreeStats(folders=folders, files=files)

    async def get_child_stats(self, parent: Node) -> list[ChildStats]:
        prefix = parent.subtree_prefix
        child_id = func.split_part(func.substr(Node.path, len(prefix) + 1), "/", 1)
        rows = await self.db_session.execute(
            select(
                child_id.label("child_id"),
                folder_count,
                file_count,
                func.coalesce(func.sum(Node.size), 0),
            )
            .where(Node.path.like(f"{prefix}%"), Node.path != prefix)
            .group_by("child_id")
        )
        return [
            ChildStats(id=child_id, folders=folders, files=files, bytes=byte_count)
            for child_id, folders, files, byte_count in rows
        ]
