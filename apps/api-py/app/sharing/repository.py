from collections.abc import Sequence

from sqlalchemy import select

from app.db import SessionDep
from app.sharing.models import Share, ShareMode


class ShareRepository:
    def __init__(self, db_session: SessionDep) -> None:
        self.db_session = db_session

    async def find_shared_node_ids(
        self, node_ids: Sequence[str], grantee_email: str
    ) -> Sequence[str]:
        shared_node_ids = await self.db_session.scalars(
            select(Share.node_id).where(
                Share.node_id.in_(node_ids),
                Share.mode == ShareMode.RESTRICTED,
                Share.grantee_email == grantee_email,
            )
        )
        return shared_node_ids.all()
