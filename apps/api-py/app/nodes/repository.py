from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db import SessionDep
from app.nodes.models import Node, NodeType

ROOT_PATH = "/"


class NodeRepository:
    def __init__(self, db_session: SessionDep) -> None:
        self.db_session = db_session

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
