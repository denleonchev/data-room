from concurrent.futures import ThreadPoolExecutor

import httpx2
import pytest

from tests.contract.common.factories.nodes import RootNodeFactory
from tests.contract.common.factories.users import UserFactory
from tests.contract.common.helpers import (
    UNAUTHORIZED,
    build_session_headers,
    get_as_user,
)

pytestmark = pytest.mark.python_pending


def test_first_request_creates_the_data_room(api_client: httpx2.Client) -> None:
    response = get_as_user(api_client, UserFactory(), "/data-room")

    data_room = response.json()
    assert response.status_code == 200
    assert data_room == {
        "id": data_room["id"],
        "type": "FOLDER",
        "name": "My Data Room",
        "parentId": None,
        "size": None,
        "mimeType": None,
        "status": None,
        "createdAt": data_room["createdAt"],
        "updatedAt": data_room["updatedAt"],
    }


def test_existing_data_room_is_returned(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user, name="Renamed room")

    response = get_as_user(api_client, user, "/data-room")

    assert response.status_code == 200
    assert response.json()["id"] == data_room.id
    assert response.json()["name"] == "Renamed room"


def test_concurrent_first_requests_get_the_same_data_room(
    api_client: httpx2.Client,
) -> None:
    headers = build_session_headers(UserFactory())

    def get_data_room(_request_number: int) -> httpx2.Response:
        return api_client.get("/data-room", headers=headers)

    with ThreadPoolExecutor(max_workers=5) as executor:
        responses = list(executor.map(get_data_room, range(5)))

    assert [response.status_code for response in responses] == [200] * 5
    assert len({response.json()["id"] for response in responses}) == 1


def test_data_room_is_401_without_a_session(api_client: httpx2.Client) -> None:
    response = api_client.get("/data-room")

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
