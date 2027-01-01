from typing import Annotated

from fastapi import Depends

from app.nodes.errors import DataRoomMissingError
from app.nodes.models import Node
from app.nodes.repository import NodeRepository

DEFAULT_DATA_ROOM_NAME = "My Data Room"


class NodeService:
    def __init__(self, repository: Annotated[NodeRepository, Depends()]) -> None:
        self.repository = repository

    async def get_or_create_data_room(self, user_id: str) -> Node:
        data_room = await self.repository.find_root_node(user_id)
        if data_room is not None:
            return data_room

        await self.repository.create_root_node_if_missing(
            user_id, DEFAULT_DATA_ROOM_NAME
        )
        data_room = await self.repository.find_root_node(user_id)
        if data_room is None:
            raise DataRoomMissingError
        return data_room
