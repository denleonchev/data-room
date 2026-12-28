from factory.alchemy import SQLAlchemyModelFactory
from factory.declarations import LazyFunction, SelfAttribute, SubFactory

from app.nodes.models import Node, NodeType
from tests.contract.common.factories.base import db_session, generate_id, get_utc_now
from tests.contract.common.factories.users import UserFactory


class RootNodeFactory(SQLAlchemyModelFactory):
    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = Node
        sqlalchemy_session = db_session
        sqlalchemy_session_persistence = "commit"

    class Params:
        owner = SubFactory(UserFactory)

    id = LazyFunction(generate_id)
    type = NodeType.FOLDER
    name = "My Data Room"
    owner_id = SelfAttribute("owner.id")
    parent_id = None
    path = "/"
    created_at = LazyFunction(get_utc_now)
    updated_at = LazyFunction(get_utc_now)
