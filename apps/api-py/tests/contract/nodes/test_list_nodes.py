from datetime import datetime, timedelta

import httpx2
import pytest

from app.nodes.models import FileStatus
from tests.contract.common.factories.base import get_utc_now
from tests.contract.common.factories.nodes import (
    FileFactory,
    FolderFactory,
    RootNodeFactory,
)
from tests.contract.common.factories.shares import (
    PublicLinkFactory,
    RestrictedShareFactory,
)
from tests.contract.common.factories.users import UserFactory
from tests.contract.common.helpers import UNAUTHORIZED, get_as_user

pytestmark = pytest.mark.python_pending

NODE_NOT_FOUND = {
    "statusCode": 404,
    "message": "Node not found",
    "error": "NodeNotFoundError",
}


def get_node_names(response: httpx2.Response) -> list[str]:
    return [node["name"] for node in response.json()["nodes"]]


def test_nodes_without_a_parent_lists_the_data_room(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    folder = FolderFactory(parent=data_room, name="Legal")
    FolderFactory(parent=folder, name="Nested")

    response = get_as_user(api_client, user, "/nodes")

    assert response.status_code == 200
    assert response.json()["viewerRole"] == "OWNER"
    assert get_node_names(response) == ["Legal"]


def test_nodes_of_a_new_user_are_empty(api_client: httpx2.Client) -> None:
    response = get_as_user(api_client, UserFactory(), "/nodes")

    assert response.status_code == 200
    assert response.json() == {"nodes": [], "viewerRole": "OWNER"}


def test_nodes_are_returned_with_all_their_fields(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    file = FileFactory(
        parent=data_room,
        name="contract.pdf",
        size=2048,
        created_at=datetime(2026, 1, 2, 3, 4, 5),
        updated_at=datetime(2026, 1, 2, 3, 4, 5, 678000),
    )

    response = get_as_user(api_client, user, "/nodes", {"parentId": data_room.id})

    assert response.json()["nodes"] == [
        {
            "id": file.id,
            "type": "FILE",
            "name": "contract.pdf",
            "parentId": data_room.id,
            "size": 2048,
            "mimeType": "application/pdf",
            "status": "READY",
            "createdAt": "2026-01-02T03:04:05.000Z",
            "updatedAt": "2026-01-02T03:04:05.678Z",
        }
    ]


def test_nodes_are_sorted_folders_first_then_by_name(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    FileFactory(parent=data_room, name="a.pdf")
    FolderFactory(parent=data_room, name="Zoning")
    FileFactory(parent=data_room, name="b.pdf")
    FolderFactory(parent=data_room, name="Audit")

    response = get_as_user(api_client, user, "/nodes")

    assert get_node_names(response) == ["Audit", "Zoning", "a.pdf", "b.pdf"]


def test_shared_folder_is_listed_for_its_grantee(api_client: httpx2.Client) -> None:
    grantee = UserFactory()
    folder = FolderFactory()
    FileFactory(parent=folder, name="contract.pdf")
    RestrictedShareFactory(node=folder, grantee_email=grantee.email)

    response = get_as_user(api_client, grantee, "/nodes", {"parentId": folder.id})

    assert response.status_code == 200
    assert response.json()["viewerRole"] == "VIEWER"
    assert get_node_names(response) == ["contract.pdf"]


def test_share_opens_the_folders_nested_below_it(api_client: httpx2.Client) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory()
    nested_folder = FolderFactory(parent=FolderFactory(parent=shared_folder))
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = get_as_user(
        api_client, grantee, "/nodes", {"parentId": nested_folder.id}
    )

    assert response.status_code == 200
    assert response.json() == {"nodes": [], "viewerRole": "VIEWER"}


def test_grantee_is_matched_whatever_the_case_of_their_email(
    api_client: httpx2.Client,
) -> None:
    grantee = UserFactory(email="Grantee@Example.com")
    folder = FolderFactory()
    RestrictedShareFactory(node=folder, grantee_email="grantee@example.com")

    response = get_as_user(api_client, grantee, "/nodes", {"parentId": folder.id})

    assert response.status_code == 200


def test_share_does_not_open_the_folder_above_it(api_client: httpx2.Client) -> None:
    grantee = UserFactory()
    parent = FolderFactory()
    RestrictedShareFactory(
        node=FolderFactory(parent=parent), grantee_email=grantee.email
    )

    response = get_as_user(api_client, grantee, "/nodes", {"parentId": parent.id})

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_someone_elses_folder_is_404(api_client: httpx2.Client) -> None:
    folder = FolderFactory()
    RestrictedShareFactory(node=folder, grantee_email="someone-else@example.com")

    response = get_as_user(api_client, UserFactory(), "/nodes", {"parentId": folder.id})

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_public_link_does_not_open_the_folder_by_its_id(
    api_client: httpx2.Client,
) -> None:
    folder = FolderFactory()
    PublicLinkFactory(node=folder)

    response = get_as_user(api_client, UserFactory(), "/nodes", {"parentId": folder.id})

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_file_has_no_nodes_inside(api_client: httpx2.Client) -> None:
    user = UserFactory()
    file = FileFactory(parent=RootNodeFactory(owner=user))

    response = get_as_user(api_client, user, "/nodes", {"parentId": file.id})

    assert response.status_code == 200
    assert response.json() == {"nodes": [], "viewerRole": "OWNER"}


def test_shared_file_opens_for_its_grantee(api_client: httpx2.Client) -> None:
    grantee = UserFactory()
    file = FileFactory()
    RestrictedShareFactory(node=file, grantee_email=grantee.email)

    response = get_as_user(api_client, grantee, "/nodes", {"parentId": file.id})

    assert response.status_code == 200
    assert response.json() == {"nodes": [], "viewerRole": "VIEWER"}


def test_unknown_parent_is_404(api_client: httpx2.Client) -> None:
    response = get_as_user(api_client, UserFactory(), "/nodes", {"parentId": "unknown"})

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_empty_parent_id_is_400(api_client: httpx2.Client) -> None:
    response = get_as_user(api_client, UserFactory(), "/nodes", {"parentId": ""})

    assert response.status_code == 400
    assert response.json()["statusCode"] == 400
    assert response.json()["message"] == "Validation failed"


def test_uploads_pending_for_over_a_day_are_not_listed(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    two_days_ago = get_utc_now() - timedelta(days=2)
    FileFactory(
        parent=data_room,
        name="abandoned.pdf",
        status=FileStatus.PENDING,
        created_at=two_days_ago,
    )
    FileFactory(parent=data_room, name="uploading.pdf", status=FileStatus.PENDING)
    FileFactory(parent=data_room, name="uploaded.pdf", created_at=two_days_ago)

    response = get_as_user(api_client, user, "/nodes")

    assert get_node_names(response) == ["uploaded.pdf", "uploading.pdf"]


def test_nodes_is_401_without_a_session(api_client: httpx2.Client) -> None:
    response = api_client.get("/nodes")

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
