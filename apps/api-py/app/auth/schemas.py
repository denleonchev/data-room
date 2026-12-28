from app.schemas import ApiSchema


class UserDto(ApiSchema):
    id: str
    email: str
    name: str
    image: str | None
    email_verified: bool


class MeDto(ApiSchema):
    user: UserDto
