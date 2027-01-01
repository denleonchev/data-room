from collections.abc import Sequence

from sqlalchemy import exists, select

from app.db import SessionDep
from app.sharing.models import Share, ShareMode


class ShareRepository:
    def __init__(self, db_session: SessionDep) -> None:
        self.db_session = db_session

    async def has_restricted_share(
        self, node_ids: Sequence[str], grantee_email: str
    ) -> bool:
        has_share = await self.db_session.scalar(
            select(
                exists().where(
                    Share.node_id.in_(node_ids),
                    Share.mode == ShareMode.RESTRICTED,
                    Share.grantee_email == grantee_email,
                )
            )
        )
        return bool(has_share)
