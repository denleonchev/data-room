from typing import Literal

from pydantic import BaseModel


class HealthDto(BaseModel):
    status: Literal["ok"]
    service: str
