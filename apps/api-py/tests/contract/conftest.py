import os
from collections.abc import Iterator

import httpx2
import pytest


@pytest.fixture(scope="session")
def api_client() -> Iterator[httpx2.Client]:
    base_url = os.environ.get("BASE_URL")
    if not base_url:
        pytest.exit("BASE_URL is not set: point it at a running API", returncode=2)
    with httpx2.Client(base_url=base_url, timeout=10) as client:
        yield client
