# Lesson 21, challenge 1: the order docker compose starts services in.
# Replace each NotImplementedError with your code. Keep the signatures.

# The stack from the lesson, as the dict a YAML parser would give you.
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
    raise NotImplementedError("handle the three shapes of depends_on: missing, a list, a dict")


def start_order(services: dict[str, dict]) -> list[str]:
    """Every service name, each one after everything it depends on."""
    raise NotImplementedError("repeatedly start the alphabetically first service whose dependencies have all started")
