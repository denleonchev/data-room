from concurrent.futures import ThreadPoolExecutor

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
from tests.contract.common.helpers import (
    NODE_NOT_FOUND,
    UNAUTHORIZED,
    build_session_headers,
    get_as_user,
    post_as_user,
)

MAX_TREE_DEPTH = 32


def create_folder(
    api_client: httpx2.Client, user: User, parent_id: str, name: str = "Legal"
) -> httpx2.Response:
    return post_as_user(
        api_client, user, "/folders", {"parentId": parent_id, "name": name}
    )


def build_name_conflict(name: str) -> dict[str, int | str]:
    return {
        "statusCode": 409,
        "message": f'A file or folder named "{name}" already exists here',
        "error": "NodeNameConflictError",
    }


def seed_folder_at_depth(owner: User, depth: int) -> Node:
    folder = RootNodeFactory(owner=owner)
    for _ in range(depth):
        folder = FolderFactory(parent=folder)
    return folder


def test_created_folder_is_returned_and_listed(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)

    response = create_folder(api_client, user, data_room.id)

    folder = response.json()
    assert response.status_code == 201
    assert folder == {
        "id": folder["id"],
        "type": "FOLDER",
        "name": "Legal",
        "parentId": data_room.id,
        "size": None,
        "mimeType": None,
        "status": None,
        "createdAt": folder["createdAt"],
        "updatedAt": folder["updatedAt"],
    }
    assert get_as_user(api_client, user, "/nodes").json()["nodes"] == [folder]


def test_folder_created_in_a_nested_folder_gets_its_breadcrumb(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    parent = FolderFactory(parent=data_room)

    folder = create_folder(api_client, user, parent.id).json()

    breadcrumb = get_as_user(api_client, user, f"/nodes/{folder['id']}/breadcrumb")
    assert [node["id"] for node in breadcrumb.json()] == [
        data_room.id,
        parent.id,
        folder["id"],
    ]


@pytest.mark.parametrize(
    ("name", "saved_name"),
    [
        ("  Legal \n", "Legal"),
        ("Договоры 2026", "Договоры 2026"),
        ("a" * 255, "a" * 255),
    ],
)
def test_folder_name_is_trimmed_and_saved(
    api_client: httpx2.Client, name: str, saved_name: str
) -> None:
    user = UserFactory()

    response = create_folder(api_client, user, RootNodeFactory(owner=user).id, name)

    assert response.status_code == 201
    assert response.json()["name"] == saved_name


@pytest.mark.parametrize(
    "name", ["", "   ", "a" * 256, "Legal/Contracts", "Le\ngal", "Le\x00gal", "\x7f"]
)
def test_invalid_folder_name_is_400(api_client: httpx2.Client, name: str) -> None:
    user = UserFactory()

    response = create_folder(api_client, user, RootNodeFactory(owner=user).id, name)

    assert response.status_code == 400
    assert response.json()["statusCode"] == 400
    assert response.json()["message"] == "Validation failed"


@pytest.mark.parametrize("body", [{}, {"name": "Legal"}, {"parentId": "", "name": "a"}])
def test_folder_without_a_parent_id_is_400(
    api_client: httpx2.Client, body: dict[str, str]
) -> None:
    response = post_as_user(api_client, UserFactory(), "/folders", body)

    assert response.status_code == 400
    assert response.json()["message"] == "Validation failed"


@pytest.mark.parametrize("sibling_factory", [FolderFactory, FileFactory])
def test_folder_name_taken_by_a_sibling_is_409(
    api_client: httpx2.Client, sibling_factory: type[FolderFactory]
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    sibling_factory(parent=data_room, name="Legal")

    response = create_folder(api_client, user, data_room.id, "Legal")

    assert response.status_code == 409
    assert response.json() == build_name_conflict("Legal")


def test_folder_name_can_repeat_in_another_folder(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    legal = FolderFactory(parent=data_room, name="Legal")

    response = create_folder(api_client, user, legal.id, "Legal")

    assert response.status_code == 201


def test_only_one_of_concurrent_folders_with_the_same_name_is_created(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    headers = build_session_headers(user)

    def create_legal_folder(_request_number: int) -> httpx2.Response:
        return api_client.post(
            "/folders",
            json={"parentId": data_room.id, "name": "Legal"},
            headers=headers,
        )

    with ThreadPoolExecutor(max_workers=5) as executor:
        responses = list(executor.map(create_legal_folder, range(5)))

    status_codes = sorted(response.status_code for response in responses)
    assert status_codes == [201, 409, 409, 409, 409]


def test_folder_can_be_created_at_the_depth_limit(api_client: httpx2.Client) -> None:
    user = UserFactory()
    parent = seed_folder_at_depth(user, MAX_TREE_DEPTH - 1)

    response = create_folder(api_client, user, parent.id)

    assert response.status_code == 201


def test_folder_past_the_depth_limit_is_400(api_client: httpx2.Client) -> None:
    user = UserFactory()
    parent = seed_folder_at_depth(user, MAX_TREE_DEPTH)

    response = create_folder(api_client, user, parent.id)

    assert response.status_code == 400
    assert response.json() == {
        "statusCode": 400,
        "message": "Folders can't be nested any deeper",
        "error": "TreeTooDeepError",
    }


def test_folder_inside_a_file_is_404(api_client: httpx2.Client) -> None:
    user = UserFactory()
    file = FileFactory(parent=RootNodeFactory(owner=user))

    response = create_folder(api_client, user, file.id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_grantee_cannot_create_a_folder(api_client: httpx2.Client) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory()
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = create_folder(api_client, grantee, shared_folder.id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_folder_in_an_unknown_parent_is_404(api_client: httpx2.Client) -> None:
    response = create_folder(api_client, UserFactory(), "unknown")

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_create_folder_is_401_without_a_session(api_client: httpx2.Client) -> None:
    response = api_client.post(
        "/folders", json={"parentId": FolderFactory().id, "name": "Legal"}
    )

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
