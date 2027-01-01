from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.auth.current_user import CurrentUser
from app.nodes.schemas import (
    BreadcrumbDto,
    ChildStatsDto,
    CreateFolderDto,
    ListNodesQueryDto,
    ListNodesResponseDto,
    NodeDto,
    SubtreeStatsDto,
    UpdateNodeDto,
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


@router.get("/nodes/child-stats")
async def get_child_stats(
    current_user: CurrentUser,
    query: Annotated[ListNodesQueryDto, Query()],
    node_service: Annotated[NodeService, Depends()],
) -> list[ChildStatsDto]:
    child_stats = await node_service.get_child_stats(current_user, query.parent_id)
    return [ChildStatsDto.model_validate(stats) for stats in child_stats]


@router.get("/nodes/{node_id}/subtree-stats")
async def get_subtree_stats(
    node_id: str,
    current_user: CurrentUser,
    node_service: Annotated[NodeService, Depends()],
) -> SubtreeStatsDto:
    subtree_stats = await node_service.get_subtree_stats(current_user, node_id)
    return SubtreeStatsDto.model_validate(subtree_stats)


@router.post("/folders", status_code=201)
async def create_folder(
    body: CreateFolderDto,
    current_user: CurrentUser,
    node_service: Annotated[NodeService, Depends()],
) -> NodeDto:
    folder = await node_service.create_folder(current_user, body.parent_id, body.name)
    return NodeDto.model_validate(folder)


@router.patch("/nodes/{node_id}")
async def update_node(
    node_id: str,
    body: UpdateNodeDto,
    current_user: CurrentUser,
    node_service: Annotated[NodeService, Depends()],
) -> NodeDto:
    node = await node_service.update_node(
        current_user, node_id, body.name, body.parent_id
    )
    return NodeDto.model_validate(node)


@router.delete("/nodes/{node_id}", status_code=204)
async def delete_node(
    node_id: str,
    current_user: CurrentUser,
    node_service: Annotated[NodeService, Depends()],
) -> None:
    await node_service.delete_node(current_user, node_id)
