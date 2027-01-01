import httpx2
import pytest

from app.auth.models import User
from app.nodes.models import FileStatus
from tests.contract.common.factories.nodes import (
    FileFactory,
    FolderFactory,
    RootNodeFactory,
)
from tests.contract.common.factories.shares import RestrictedShareFactory
from tests.contract.common.factories.users import UserFactory
from tests.contract.common.helpers import NODE_NOT_FOUND, UNAUTHORIZED, get_as_user

pytestmark = pytest.mark.python_pending


def get_child_stats(
    api_client: httpx2.Client, user: User, parent_id: str | None = None
) -> httpx2.Response:
    params = None if parent_id is None else {"parentId": parent_id}
    return get_as_user(api_client, user, "/nodes/child-stats", params)


def test_child_stats_count_everything_below_each_child(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    legal = FolderFactory(parent=data_room)
    contracts = FolderFactory(parent=legal)
    FileFactory(parent=legal, size=100)
    FileFactory(parent=contracts, size=20)
    finance = FolderFactory(parent=data_room)
    FileFactory(parent=finance, size=3)

    response = get_child_stats(api_client, user, data_room.id)

    assert response.status_code == 200
    assert sorted(response.json(), key=lambda stats: stats["bytes"]) == [
        {"id": finance.id, "folders": 0, "files": 1, "bytes": 3},
        {"id": legal.id, "folders": 1, "files": 2, "bytes": 120},
    ]


def test_child_stats_omit_files_and_empty_folders(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    FolderFactory(parent=data_room)
    FileFactory(parent=data_room)

    response = get_child_stats(api_client, user, data_room.id)

    assert response.status_code == 200
    assert response.json() == []


def test_child_stats_without_a_parent_describe_the_data_room(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))
    FolderFactory(parent=folder)

    response = get_child_stats(api_client, user)

    assert response.status_code == 200
    assert response.json() == [{"id": folder.id, "folders": 1, "files": 0, "bytes": 0}]


def test_child_stats_leave_out_nodes_outside_the_parent(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    parent = FolderFactory(parent=data_room)
    child = FolderFactory(parent=parent)
    FileFactory(parent=child, size=10)
    FileFactory(parent=FolderFactory(parent=data_room))

    response = get_child_stats(api_client, user, parent.id)

    assert response.json() == [{"id": child.id, "folders": 0, "files": 1, "bytes": 10}]


def test_child_stats_count_unfinished_uploads(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))
    FileFactory(parent=folder, size=10, status=FileStatus.PENDING)

    response = get_child_stats(api_client, user)

    assert response.json() == [{"id": folder.id, "folders": 0, "files": 1, "bytes": 10}]


def test_child_stats_add_up_sizes_beyond_32_bits(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))
    FileFactory(parent=folder, size=2_000_000_000)
    FileFactory(parent=folder, size=2_000_000_000)

    response = get_child_stats(api_client, user)

    assert response.json()[0]["bytes"] == 4_000_000_000


def test_child_stats_of_a_shared_folder_open_for_its_grantee(
    api_client: httpx2.Client,
) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory()
    child = FolderFactory(parent=shared_folder)
    FileFactory(parent=child, size=10)
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = get_child_stats(api_client, grantee, shared_folder.id)

    assert response.status_code == 200
    assert response.json() == [{"id": child.id, "folders": 0, "files": 1, "bytes": 10}]


def test_child_stats_of_someone_elses_folder_are_404(
    api_client: httpx2.Client,
) -> None:
    response = get_child_stats(api_client, UserFactory(), FolderFactory().id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_child_stats_of_an_unknown_parent_are_404(api_client: httpx2.Client) -> None:
    response = get_child_stats(api_client, UserFactory(), "unknown")

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_child_stats_of_an_empty_parent_id_are_400(api_client: httpx2.Client) -> None:
    response = get_child_stats(api_client, UserFactory(), "")

    assert response.status_code == 400
    assert response.json()["statusCode"] == 400
    assert response.json()["message"] == "Validation failed"


def test_child_stats_are_401_without_a_session(api_client: httpx2.Client) -> None:
    response = api_client.get("/nodes/child-stats")

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
