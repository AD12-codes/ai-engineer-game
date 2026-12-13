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


def listens_on(service: dict, port: int) -> bool:
    return any(container == port for _, container in port_pairs(service))


def who_answers(url: str, caller: str, services: dict[str, dict]) -> str | None:
    """The service that answers `url` when `caller` requests it, or None."""
    parts = urlsplit(url)
    hostname, port = parts.hostname, parts.port

    if caller == "host":
        # Your laptop only sees published ports, and only under the name localhost.
        if hostname != "localhost":
            return None
        for name, service in services.items():
            if any(host == port for host, _ in port_pairs(service)):
                return name
        return None

    # Inside a container, localhost is that container; any other name is a service.
    target = caller if hostname == "localhost" else hostname
    if target in services and listens_on(services[target], port):
        return target
    return None
