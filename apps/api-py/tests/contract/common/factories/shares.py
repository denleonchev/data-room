from factory.alchemy import SQLAlchemyModelFactory
from factory.declarations import LazyFunction, SelfAttribute, SubFactory

from app.sharing.models import Share, ShareMode, ShareRole
from tests.contract.common.factories.base import db_session, generate_id, get_utc_now
from tests.contract.common.factories.nodes import FolderFactory


class RestrictedShareFactory(SQLAlchemyModelFactory):
    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = Share
        sqlalchemy_session = db_session
        sqlalchemy_session_persistence = "commit"

    class Params:
        node = SubFactory(FolderFactory)

    id = LazyFunction(generate_id)
    node_id = SelfAttribute("node.id")
    mode = ShareMode.RESTRICTED
    role = ShareRole.VIEWER
    grantee_email = "grantee@example.com"
    created_at = LazyFunction(get_utc_now)
    updated_at = LazyFunction(get_utc_now)


class PublicLinkFactory(RestrictedShareFactory):
    mode = ShareMode.PUBLIC_LINK
    token = LazyFunction(generate_id)
    grantee_email = None
