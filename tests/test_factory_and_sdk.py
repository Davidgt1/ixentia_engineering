import httpx
import pytest
from ixentia_auth import encode_token
from ixentia_sdk import CircuitBreaker, CircuitOpenError, create_service_app
from ixentia_sdk.http import SsrfError, assert_destination_allowed


async def test_health_is_public(jwt_keys: tuple[str, str]) -> None:
    app = create_service_app(service_name="audit-service")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_prod_disables_docs() -> None:
    app = create_service_app(service_name="audit-service", env="prod", allowed_hosts=["localhost"])
    assert app.docs_url is None
    assert app.redoc_url is None
    assert app.openapi_url is None


async def test_missing_token_is_401() -> None:
    app = create_service_app(service_name="audit-service")

    @app.get("/api/v1/audit-events")
    def events() -> dict[str, str]:
        return {"ok": "yes"}

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/v1/audit-events")
    assert response.status_code == 401
    assert response.json()["detail"] == "No autorizado"


async def test_wrong_audience_is_401(jwt_keys: tuple[str, str]) -> None:
    private, _ = jwt_keys
    app = create_service_app(service_name="audit-service")
    token = encode_token(
        private_key=private,
        subject="user-1",
        tenant_id="11111111-1111-1111-1111-111111111111",
        audience="project-service",
        role="engineer",
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get(
            "/api/v1/audit-events",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert response.status_code == 401


def test_circuit_opens() -> None:
    breaker = CircuitBreaker(failure_threshold=2, reset_seconds=30)
    breaker.record_failure()
    breaker.record_failure()
    with pytest.raises(CircuitOpenError):
        breaker.before_call()


def test_ssrf_blocks_metadata_and_loopback() -> None:
    with pytest.raises(SsrfError):
        assert_destination_allowed("http://169.254.169.254/latest", set())
    with pytest.raises(SsrfError):
        assert_destination_allowed("https://127.0.0.1/admin", set())
    assert_destination_allowed("https://mock-vendor-service:8000/health/live", {"mock-vendor-service"}) is None
