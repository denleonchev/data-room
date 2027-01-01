from datetime import datetime

import httpx2

from app.auth.models import User
from app.nodes.models import Node
from tests.contract.common.factories.nodes import (
    MAX_TREE_DEPTH,
    FileFactory,
    FolderFactory,
    RootNodeFactory,
    seed_folder_at_depth,
)
from tests.contract.common.factories.shares import RestrictedShareFactory
from tests.contract.common.factories.users import UserFactory
from tests.contract.common.helpers import (
    NODE_NOT_FOUND,
    build_name_conflict,
    get_as_user,
    patch_as_user,
)

MOVE_INTO_OWN_SUBTREE = {
    "statusCode": 400,
    "message": "A folder can't be moved into itself or one of its own subfolders",
    "error": "NodeMoveIntoOwnSubtreeError",
}


def move_node(
    api_client: httpx2.Client, user: User, node: Node, destination_id: str
) -> httpx2.Response:
    return patch_as_user(
        api_client, user, f"/nodes/{node.id}", {"parentId": destination_id}
    )


def get_children(
    api_client: httpx2.Client, user: User, parent: Node
) -> list[dict[str, object]]:
    return get_as_user(api_client, user, "/nodes", {"parentId": parent.id}).json()[
        "nodes"
    ]


def get_breadcrumb_ids(api_client: httpx2.Client, user: User, node: Node) -> list[str]:
    response = get_as_user(api_client, user, f"/nodes/{node.id}/breadcrumb")
    return [breadcrumb["id"] for breadcrumb in response.json()]


def test_moved_node_leaves_its_folder_for_the_new_one(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    source = FolderFactory(parent=data_room)
    destination = FolderFactory(parent=data_room)
    file = FileFactory(parent=source, name="contract.pdf")

    response = move_node(api_client, user, file, destination.id)

    assert response.status_code == 200
    assert response.json()["id"] == file.id
    assert response.json()["name"] == "contract.pdf"
    assert response.json()["parentId"] == destination.id
    assert get_children(api_client, user, source) == []
    assert get_children(api_client, user, destination) == [response.json()]


def test_moved_folder_takes_its_whole_subtree_along(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    source = FolderFactory(parent=data_room)
    destination = FolderFactory(parent=FolderFactory(parent=data_room))
    moved_folder = FolderFactory(parent=source)
    nested_folder = FolderFactory(parent=moved_folder)
    file = FileFactory(parent=nested_folder, size=10)
    staying_file = FileFactory(parent=source)

    response = move_node(api_client, user, moved_folder, destination.id)

    assert response.status_code == 200
    assert get_breadcrumb_ids(api_client, user, file) == [
        data_room.id,
        destination.parent_id,
        destination.id,
        moved_folder.id,
        nested_folder.id,
        file.id,
    ]
    assert get_breadcrumb_ids(api_client, user, staying_file) == [
        data_room.id,
        source.id,
        staying_file.id,
    ]
    child_stats = get_as_user(
        api_client, user, "/nodes/child-stats", {"parentId": destination.id}
    )
    assert child_stats.json() == [
        {"id": moved_folder.id, "folders": 1, "files": 1, "bytes": 10}
    ]


def test_folder_can_be_moved_up_to_the_data_room(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    folder = FolderFactory(parent=FolderFactory(parent=data_room))
    file = FileFactory(parent=folder)

    response = move_node(api_client, user, folder, data_room.id)

    assert response.status_code == 200
    assert get_breadcrumb_ids(api_client, user, file) == [
        data_room.id,
        folder.id,
        file.id,
    ]


def test_move_does_not_touch_the_dates_of_nodes_inside(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    destination = FolderFactory(parent=data_room)
    folder = FolderFactory(parent=data_room)
    FileFactory(parent=folder, updated_at=datetime(2026, 1, 2, 3, 4, 5))

    move_node(api_client, user, folder, destination.id)

    [file] = get_children(api_client, user, folder)
    assert file["updatedAt"] == "2026-01-02T03:04:05.000Z"


def test_move_to_the_current_folder_succeeds(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    folder = FolderFactory(parent=data_room)

    response = move_node(api_client, user, folder, data_room.id)

    assert response.status_code == 200
    assert response.json()["parentId"] == data_room.id


def test_node_can_be_renamed_and_moved_at_once(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    destination = FolderFactory(parent=data_room)
    folder = FolderFactory(parent=data_room)

    response = patch_as_user(
        api_client,
        user,
        f"/nodes/{folder.id}",
        {"name": "Contracts", "parentId": destination.id},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Contracts"
    assert response.json()["parentId"] == destination.id


def test_move_to_a_folder_with_the_name_taken_is_409(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    destination = FolderFactory(parent=data_room)
    FileFactory(parent=destination, name="Legal")
    folder = FolderFactory(parent=data_room, name="Legal")
    file = FileFactory(parent=folder)

    response = move_node(api_client, user, folder, destination.id)

    assert response.status_code == 409
    assert response.json() == build_name_conflict("Legal")
    assert get_breadcrumb_ids(api_client, user, file) == [
        data_room.id,
        folder.id,
        file.id,
    ]


def test_moving_the_data_room_is_400(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    folder = FolderFactory(parent=data_room)

    response = move_node(api_client, user, data_room, folder.id)

    assert response.status_code == 400
    assert response.json() == {
        "statusCode": 400,
        "message": "A Data Room can't be moved",
        "error": "RootNodeError",
    }


def test_moving_a_folder_into_itself_is_400(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))

    response = move_node(api_client, user, folder, folder.id)

    assert response.status_code == 400
    assert response.json() == MOVE_INTO_OWN_SUBTREE


def test_moving_a_folder_into_its_own_subfolder_is_400(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))
    nested_folder = FolderFactory(parent=FolderFactory(parent=folder))

    response = move_node(api_client, user, folder, nested_folder.id)

    assert response.status_code == 400
    assert response.json() == MOVE_INTO_OWN_SUBTREE


def test_moving_past_the_depth_limit_is_400(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    deepest_folder = seed_folder_at_depth(data_room, MAX_TREE_DEPTH)
    folder = FolderFactory(parent=data_room)

    response = move_node(api_client, user, folder, deepest_folder.id)

    assert response.status_code == 400
    assert response.json()["error"] == "TreeTooDeepError"


def test_moving_into_a_file_is_404(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    file = FileFactory(parent=data_room)
    folder = FolderFactory(parent=data_room)

    response = move_node(api_client, user, folder, file.id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_moving_into_someone_elses_shared_folder_is_404(
    api_client: httpx2.Client,
) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory()
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)
    folder = FolderFactory(parent=RootNodeFactory(owner=grantee))

    response = move_node(api_client, grantee, folder, shared_folder.id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_grantee_cannot_move_a_shared_folder(api_client: httpx2.Client) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory()
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)
    own_data_room = RootNodeFactory(owner=grantee)

    response = move_node(api_client, grantee, shared_folder, own_data_room.id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_moving_to_an_empty_parent_id_is_400(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))

    response = move_node(api_client, user, folder, "")

    assert response.status_code == 400
    assert response.json()["message"] == "Validation failed"
