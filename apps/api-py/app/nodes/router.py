from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.current_user import CurrentUser
from app.nodes.schemas import NodeDto
from app.nodes.service import NodeService

router = APIRouter()


@router.get("/data-room")
async def get_data_room(
    current_user: CurrentUser, node_service: Annotated[NodeService, Depends()]
) -> NodeDto:
    data_room = await node_service.get_or_create_data_room(current_user.id)
    return NodeDto.model_validate(data_room)
