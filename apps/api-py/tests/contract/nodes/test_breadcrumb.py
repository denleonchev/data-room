import httpx2
import pytest

from app.auth.models import User
from app.nodes.models import Node
from tests.contract.common.factories.nodes import (
    FileFactory,
    FolderFactory,
    RootNodeFactory,
)
from tests.contract.common.factories.shares import RestrictedShareFactory
from tests.contract.common.factories.users import UserFactory
from tests.contract.common.helpers import NODE_NOT_FOUND, UNAUTHORIZED, get_as_user

pytestmark = pytest.mark.python_pending


def get_breadcrumb(
    api_client: httpx2.Client, user: User, node_id: str
) -> httpx2.Response:
    return get_as_user(api_client, user, f"/nodes/{node_id}/breadcrumb")


def build_breadcrumb(*nodes: Node) -> list[dict[str, str]]:
    return [{"id": node.id, "name": node.name} for node in nodes]


def test_breadcrumb_of_the_data_room_is_itself(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)

    response = get_breadcrumb(api_client, user, data_room.id)

    assert response.status_code == 200
    assert response.json() == build_breadcrumb(data_room)


def test_breadcrumb_runs_from_the_data_room_to_the_folder(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    legal = FolderFactory(parent=data_room, name="Legal")
    contracts = FolderFactory(parent=legal, name="Contracts")
    archive = FolderFactory(parent=contracts, name="Archive")

    response = get_breadcrumb(api_client, user, archive.id)

    assert response.status_code == 200
    assert response.json() == build_breadcrumb(data_room, legal, contracts, archive)


def test_breadcrumb_of_a_file_ends_with_the_file(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    file = FileFactory(parent=data_room)

    response = get_breadcrumb(api_client, user, file.id)

    assert response.status_code == 200
    assert response.json() == build_breadcrumb(data_room, file)


def test_grantee_breadcrumb_starts_at_the_shared_folder(
    api_client: httpx2.Client,
) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory(parent=FolderFactory())
    nested_folder = FolderFactory(parent=shared_folder)
    file = FileFactory(parent=nested_folder)
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = get_breadcrumb(api_client, grantee, file.id)

    assert response.status_code == 200
    assert response.json() == build_breadcrumb(shared_folder, nested_folder, file)


def test_grantee_breadcrumb_of_the_shared_folder_is_itself(
    api_client: httpx2.Client,
) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory(parent=FolderFactory())
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = get_breadcrumb(api_client, grantee, shared_folder.id)

    assert response.status_code == 200
    assert response.json() == build_breadcrumb(shared_folder)


def test_grantee_breadcrumb_starts_at_the_outermost_of_nested_shares(
    api_client: httpx2.Client,
) -> None:
    grantee = UserFactory()
    outer_folder = FolderFactory()
    inner_folder = FolderFactory(parent=outer_folder)
    RestrictedShareFactory(node=inner_folder, grantee_email=grantee.email)
    RestrictedShareFactory(node=outer_folder, grantee_email=grantee.email)

    response = get_breadcrumb(api_client, grantee, inner_folder.id)

    assert response.status_code == 200
    assert response.json() == build_breadcrumb(outer_folder, inner_folder)


def test_share_does_not_open_the_breadcrumb_of_the_folder_above_it(
    api_client: httpx2.Client,
) -> None:
    grantee = UserFactory()
    parent = FolderFactory()
    RestrictedShareFactory(
        node=FolderFactory(parent=parent), grantee_email=grantee.email
    )

    response = get_breadcrumb(api_client, grantee, parent.id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_breadcrumb_of_someone_elses_folder_is_404(api_client: httpx2.Client) -> None:
    response = get_breadcrumb(api_client, UserFactory(), FolderFactory().id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_breadcrumb_of_an_unknown_node_is_404(api_client: httpx2.Client) -> None:
    response = get_breadcrumb(api_client, UserFactory(), "unknown")

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_breadcrumb_is_401_without_a_session(api_client: httpx2.Client) -> None:
    response = api_client.get(f"/nodes/{FolderFactory().id}/breadcrumb")

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
