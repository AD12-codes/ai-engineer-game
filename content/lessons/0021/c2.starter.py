# Lesson 21, challenge 2: who answers this URL?
# Replace the NotImplementedError with your code. Keep the signatures.
from urllib.parse import urlsplit

# The lesson's stack, with one change: the API is published on host port 8080.
STACK = {
    "qdrant": {"ports": ["6333:6333"]},
    "fastpath": {"ports": ["8001:8001"]},
    "api": {"ports": ["8080:8000"]},
}


def port_pairs(service: dict) -> list[tuple[int, int]]:
    """A service's published ports as (host_port, container_port) pairs."""
    pairs = []
    for mapping in service.get("ports", []):
        host, container = mapping.split(":")
        pairs.append((int(host), int(container)))
    return pairs


def who_answers(url: str, caller: str, services: dict[str, dict]) -> str | None:
    """The service that answers `url` when `caller` requests it, or None."""
    parts = urlsplit(url)
    hostname, port = parts.hostname, parts.port
    raise NotImplementedError("three cases: the caller is the host, the hostname is localhost, the hostname is a service")
