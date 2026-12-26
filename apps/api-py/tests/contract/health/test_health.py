import httpx2


def test_health(api_client: httpx2.Client) -> None:
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "api"}
