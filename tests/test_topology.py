from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _networks(spec: dict) -> set[str]:
    networks = spec.get("networks") or []
    if isinstance(networks, dict):
        return set(networks)
    return set(networks)


def test_only_nginx_publishes_ports() -> None:
    document = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    published: list[tuple[str, str]] = []
    for name, spec in document["services"].items():
        for port in spec.get("ports") or []:
            published.append((name, str(port).split(":")[0]))
        assert spec.get("privileged") is not True
    assert published == [("nginx", "80"), ("nginx", "443")]


def test_network_segmentation() -> None:
    document = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    services = document["services"]
    assert set(document["networks"]) == {"edge", "app", "data", "vendors"}
    assert _networks(services["nginx"]) == {"edge", "app"}
    assert _networks(services["mock-vendor-service"]) == {"vendors"}
    assert _networks(services["integration-service"]) == {"app", "data", "vendors"}
    for name in ("postgres", "redis", "rabbitmq", "minio"):
        assert _networks(services[name]) == {"data"}
        assert not services[name].get("ports")
    business = [
        "identity-service",
        "project-service",
        "document-service",
        "engineering-service",
        "budget-service",
        "quality-service",
        "agent-service",
        "audit-service",
        "notification-service",
    ]
    for name in business:
        assert _networks(services[name]) == {"app", "data"}
        assert services[name]["read_only"] is True
        assert "ALL" in services[name]["cap_drop"]


def test_gateway_security_headers() -> None:
    config = (ROOT / "infra/nginx/nginx.conf").read_text(encoding="utf-8")
    headers = (ROOT / "infra/nginx/security_headers.conf").read_text(encoding="utf-8")
    proxy = (ROOT / "infra/nginx/proxy_common.conf").read_text(encoding="utf-8")
    entrypoint = (ROOT / "infra/docker/entrypoint.sh").read_text(encoding="utf-8")
    assert "limit_req_zone" in config
    assert "location /api/v1/quality" in config
    assert "zone=login" in config
    assert "client_max_body_size 25m" in config
    assert "mock-vendor" not in config
    assert "unsafe-inline" not in headers
    assert "unsafe-eval" not in headers
    assert "Strict-Transport-Security" in headers
    assert "Content-Security-Policy" in headers
    assert "proxy_hide_header X-Powered-By" in proxy
    assert 'forwarded-allow-ips="*"' not in entrypoint
    assert "ssl-cert-reqs 2" in entrypoint
