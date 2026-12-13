# Lesson 7, challenge 1: a route table filled by decorators.
# Replace each NotImplementedError with your code. Keep the signatures.
from collections.abc import Callable

Handler = Callable[..., dict]


class App:
    def __init__(self) -> None:
        # (method, path) -> handler, for example ("GET", "/health") -> health
        self.routes: dict[tuple[str, str], Handler] = {}

    def get(self, path: str) -> Callable[[Handler], Handler]:
        """Return a decorator that registers a function for GET `path`."""
        raise NotImplementedError("return a function that stores its argument in self.routes and returns it")

    def post(self, path: str) -> Callable[[Handler], Handler]:
        """Return a decorator that registers a function for POST `path`."""
        raise NotImplementedError("the same as get, with the key ('POST', path)")

    def handle(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        """Find the handler and call it. Return (status, json_body)."""
        raise NotImplementedError("look up (method, path); fall back to 405 or 404")
