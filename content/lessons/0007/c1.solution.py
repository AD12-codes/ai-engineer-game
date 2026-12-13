from collections.abc import Callable

Handler = Callable[..., dict]


class App:
    def __init__(self) -> None:
        # (method, path) -> handler, for example ("GET", "/health") -> health
        self.routes: dict[tuple[str, str], Handler] = {}

    def _route(self, method: str, path: str) -> Callable[[Handler], Handler]:
        def register(func: Handler) -> Handler:
            self.routes[(method, path)] = func
            return func

        return register

    def get(self, path: str) -> Callable[[Handler], Handler]:
        """Return a decorator that registers a function for GET `path`."""
        return self._route("GET", path)

    def post(self, path: str) -> Callable[[Handler], Handler]:
        """Return a decorator that registers a function for POST `path`."""
        return self._route("POST", path)

    def handle(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        """Find the handler and call it. Return (status, json_body)."""
        handler = self.routes.get((method, path))
        if handler is None:
            if any(known == path for _, known in self.routes):
                return 405, {"detail": "Method Not Allowed"}
            return 404, {"detail": "Not Found"}
        if method == "POST":
            return 200, handler(body)
        return 200, handler()
