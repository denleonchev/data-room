from fastapi import APIRouter

from app.auth.current_user import CurrentUser
from app.auth.schemas import MeDto, UserDto

router = APIRouter()


@router.get("/me")
async def get_me(current_user: CurrentUser) -> MeDto:
    return MeDto(user=UserDto.model_validate(current_user))
