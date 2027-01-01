from collections.abc import Sequence
from itertools import batched

import httpx2

from app.config import settings
from app.storage.errors import StorageError

MAX_OBJECTS_PER_REQUEST = 1000


def build_http_client() -> httpx2.AsyncClient:
    key = settings.supabase_service_role_key
    return httpx2.AsyncClient(
        base_url=f"{settings.supabase_url}/storage/v1",
        headers={"apikey": key, "Authorization": f"Bearer {key}"},
        timeout=10,
    )


class StorageClient:
    async def delete_objects(self, object_keys: Sequence[str]) -> None:
        try:
            async with build_http_client() as http_client:
                for keys in batched(object_keys, MAX_OBJECTS_PER_REQUEST, strict=False):
                    response = await http_client.request(
                        "DELETE",
                        f"/object/{settings.supabase_storage_bucket}",
                        json={"prefixes": keys},
                    )
                    response.raise_for_status()
        except httpx2.HTTPError as error:
            raise StorageError("Could not delete objects from Storage") from error
