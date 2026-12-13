RAGDOCS = {
    "qdrant": {"image": "qdrant/qdrant", "ports": ["6333:6333"]},
    "fastpath": {"build": "./rust/fastpath", "ports": ["8001:8001"]},
    "api": {
        "build": ".",
        "ports": ["8000:8000"],
        "depends_on": {
            "qdrant": {"condition": "service_started"},
            "fastpath": {"condition": "service_healthy"},
        },
    },
}


def dependencies(service: dict) -> dict[str, str]:
    """What one service waits for: dependency name -> condition."""
    depends_on = service.get("depends_on", {})
    if isinstance(depends_on, list):
        return {name: "service_started" for name in depends_on}
    return {name: options.get("condition", "service_started") for name, options in depends_on.items()}


def start_order(services: dict[str, dict]) -> list[str]:
    """Every service name, each one after everything it depends on."""
    waiting = {name: set(dependencies(service)) for name, service in services.items()}
    for name, deps in waiting.items():
        for dep in deps:
            if dep not in services:
                raise ValueError(f"{name} depends on unknown service {dep}")

    order: list[str] = []
    while waiting:
        ready = sorted(name for name, deps in waiting.items() if deps <= set(order))
        if not ready:
            raise ValueError(f"dependency cycle among: {', '.join(sorted(waiting))}")
        order.append(ready[0])
        del waiting[ready[0]]
    return order
