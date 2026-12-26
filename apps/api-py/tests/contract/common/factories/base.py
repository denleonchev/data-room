import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import scoped_session, sessionmaker

db_session = scoped_session(sessionmaker(expire_on_commit=False))


def get_utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def generate_id() -> str:
    return str(uuid.uuid4())
