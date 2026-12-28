import uuid
from datetime import timedelta

from factory.alchemy import SQLAlchemyModelFactory
from factory.declarations import LazyAttribute, LazyFunction, SubFactory

from app.auth.models import User, UserSession
from tests.contract.common.factories.base import db_session, generate_id, get_utc_now


def build_email(user: User) -> str:
    return f"{user.id}@example.com"


class UserFactory(SQLAlchemyModelFactory):
    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = User
        sqlalchemy_session = db_session
        sqlalchemy_session_persistence = "commit"

    id = LazyFunction(generate_id)
    name = "Ada Lovelace"
    email = LazyAttribute(build_email)
    email_verified = True
    image = None
    created_at = LazyFunction(get_utc_now)
    updated_at = LazyFunction(get_utc_now)


class UserSessionFactory(SQLAlchemyModelFactory):
    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = UserSession
        sqlalchemy_session = db_session
        sqlalchemy_session_persistence = "commit"

    id = LazyFunction(generate_id)
    token = LazyFunction(lambda: uuid.uuid4().hex)
    expires_at = LazyFunction(lambda: get_utc_now() + timedelta(days=7))
    user = SubFactory(UserFactory)
    created_at = LazyFunction(get_utc_now)
    updated_at = LazyFunction(get_utc_now)
