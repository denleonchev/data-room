import httpx2
import pytest

from app.auth.models import User
from tests.contract.common.factories.nodes import (
    FileFactory,
    FolderFactory,
    RootNodeFactory,
)
from tests.contract.common.factories.shares import RestrictedShareFactory
from tests.contract.common.factories.users import UserFactory
from tests.contract.common.helpers import NODE_NOT_FOUND, UNAUTHORIZED, get_as_user

pytestmark = pytest.mark.python_pending


def get_subtree_stats(
    api_client: httpx2.Client, user: User, node_id: str
) -> httpx2.Response:
    return get_as_user(api_client, user, f"/nodes/{node_id}/subtree-stats")


def test_subtree_stats_count_everything_below_the_folder(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    folder = FolderFactory(parent=data_room)
    nested_folder = FolderFactory(parent=folder)
    FileFactory(parent=folder)
    FileFactory(parent=nested_folder)
    FileFactory(parent=data_room)

    response = get_subtree_stats(api_client, user, folder.id)

    assert response.status_code == 200
    assert response.json() == {"folders": 1, "files": 2}


def test_subtree_stats_of_an_empty_folder_are_zero(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))

    response = get_subtree_stats(api_client, user, folder.id)

    assert response.status_code == 200
    assert response.json() == {"folders": 0, "files": 0}


def test_subtree_stats_of_a_file_are_zero(api_client: httpx2.Client) -> None:
    user = UserFactory()
    file = FileFactory(parent=RootNodeFactory(owner=user))

    response = get_subtree_stats(api_client, user, file.id)

    assert response.status_code == 200
    assert response.json() == {"folders": 0, "files": 0}


def test_subtree_stats_of_a_shared_folder_are_404_for_its_grantee(
    api_client: httpx2.Client,
) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory()
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = get_subtree_stats(api_client, grantee, shared_folder.id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_subtree_stats_of_an_unknown_node_are_404(api_client: httpx2.Client) -> None:
    response = get_subtree_stats(api_client, UserFactory(), "unknown")

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_subtree_stats_are_401_without_a_session(api_client: httpx2.Client) -> None:
    response = api_client.get(f"/nodes/{FolderFactory().id}/subtree-stats")

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
