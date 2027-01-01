from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer
from pydantic.alias_generators import to_camel


def format_utc_datetime(value: datetime) -> str:
    return f"{value.isoformat(timespec='milliseconds')}Z"


# The database columns have no time zone: without the "Z" a browser would read
# the value as local time.
UtcDatetime = Annotated[datetime, PlainSerializer(format_utc_datetime)]


class ApiSchema(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, validate_by_name=True, from_attributes=True
    )
