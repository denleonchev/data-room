from typing import Protocol

from factory.alchemy import SQLAlchemyModelFactory
from factory.declarations import (
    LazyAttribute,
    LazyFunction,
    SelfAttribute,
    Sequence,
    SubFactory,
)

from app.nodes.models import FileStatus, Node, NodeType
from tests.contract.common.factories.base import db_session, generate_id, get_utc_now
from tests.contract.common.factories.users import UserFactory

MAX_TREE_DEPTH = 32


class ParentParams(Protocol):
    parent: Node


def build_folder_name(number: int) -> str:
    return f"Folder {number}"


def build_file_name(number: int) -> str:
    return f"file-{number}.pdf"


def build_child_path(node: ParentParams) -> str:
    return f"{node.parent.path}{node.parent.id}/"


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


class FolderFactory(SQLAlchemyModelFactory):
    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = Node
        sqlalchemy_session = db_session
        sqlalchemy_session_persistence = "commit"

    class Params:
        parent = SubFactory(RootNodeFactory)

    id = LazyFunction(generate_id)
    type = NodeType.FOLDER
    name = Sequence(build_folder_name)
    owner_id = SelfAttribute("parent.owner_id")
    parent_id = SelfAttribute("parent.id")
    path = LazyAttribute(build_child_path)
    created_at = LazyFunction(get_utc_now)
    updated_at = LazyFunction(get_utc_now)


class FileFactory(FolderFactory):
    type = NodeType.FILE
    name = Sequence(build_file_name)
    size = 1024
    mime_type = "application/pdf"
    storage_key = SelfAttribute("id")
    status = FileStatus.READY


def seed_folder_at_depth(data_room: Node, depth: int) -> Node:
    folder = data_room
    for _ in range(depth):
        folder = FolderFactory(parent=folder)
    return folder
