from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.auth.current_user import CurrentUser
from app.nodes.schemas import (
    BreadcrumbDto,
    ListNodesQueryDto,
    ListNodesResponseDto,
    NodeDto,
)
from app.nodes.service import NodeService

router = APIRouter()


@router.get("/data-room")
async def get_data_room(
    current_user: CurrentUser, node_service: Annotated[NodeService, Depends()]
) -> NodeDto:
    data_room = await node_service.get_or_create_data_room(current_user.id)
    return NodeDto.model_validate(data_room)


@router.get("/nodes")
async def list_nodes(
    current_user: CurrentUser,
    query: Annotated[ListNodesQueryDto, Query()],
    node_service: Annotated[NodeService, Depends()],
) -> ListNodesResponseDto:
    listing = await node_service.list_nodes(current_user, query.parent_id)
    return ListNodesResponseDto(
        nodes=[NodeDto.model_validate(node) for node in listing.nodes],
        viewer_role=listing.viewer_role,
    )


@router.get("/nodes/{node_id}/breadcrumb")
async def get_breadcrumb(
    node_id: str,
    current_user: CurrentUser,
    node_service: Annotated[NodeService, Depends()],
) -> list[BreadcrumbDto]:
    breadcrumb = await node_service.get_breadcrumb(current_user, node_id)
    return [BreadcrumbDto.model_validate(node) for node in breadcrumb]
