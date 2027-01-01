from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from app.db import SessionDep
from app.nodes.models import FileStatus, Node, NodeType

ROOT_PATH = "/"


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
