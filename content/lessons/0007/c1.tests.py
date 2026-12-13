from challenge import App


def make_app():
    app = App()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/echo")
    def echo(body: dict) -> dict:
        return {"you_sent": body}

    return app, health, echo


def test_get_health_returns_200_and_the_dict():
    """GET /health answers (200, {"status": "ok"})."""
    app, _, _ = make_app()
    got = app.handle("GET", "/health")
    assert got == (200, {"status": "ok"}), f"expected (200, {{'status': 'ok'}}), got {got!r}"


def test_decorator_stores_the_function_in_the_table():
    """The decorator stores the handler under the key (method, path)."""
    app, health, echo = make_app()
    assert app.routes.get(("GET", "/health")) is health, f"routes should map ('GET', '/health') to health, got keys {list(app.routes)!r}"
    assert app.routes.get(("POST", "/echo")) is echo, f"routes should map ('POST', '/echo') to echo, got keys {list(app.routes)!r}"


def test_decorator_returns_the_function_unchanged():
    """After decorating, the name still holds the original function, so you can call it directly."""
    app, health, _ = make_app()
    assert callable(health), f"health should still be a function after decorating, got {health!r}. Did the decorator forget to return func?"
    assert health() == {"status": "ok"}, "calling health() directly should still work"


def test_post_handler_receives_the_body():
    """A POST handler is called with the body."""
    app, _, _ = make_app()
    got = app.handle("POST", "/echo", {"q": "hi"})
    assert got == (200, {"you_sent": {"q": "hi"}}), f"expected (200, {{'you_sent': {{'q': 'hi'}}}}), got {got!r}"


def test_unknown_path_is_404():
    """A path nobody registered gives (404, {"detail": "Not Found"})."""
    app, _, _ = make_app()
    got = app.handle("GET", "/nope")
    assert got == (404, {"detail": "Not Found"}), f"expected (404, {{'detail': 'Not Found'}}), got {got!r}"


def test_known_path_wrong_method_is_405():
    """A registered path called with the other method gives 405, not 404."""
    app, _, _ = make_app()
    got = app.handle("GET", "/echo")
    assert got == (405, {"detail": "Method Not Allowed"}), f"GET /echo: expected (405, {{'detail': 'Method Not Allowed'}}), got {got!r}"
    got = app.handle("POST", "/health", {})
    assert got == (405, {"detail": "Method Not Allowed"}), f"POST /health: expected 405, got {got!r}"


def test_same_path_two_methods():
    """GET and POST on the same path are two separate routes."""
    app = App()

    @app.get("/docs")
    def list_docs() -> dict:
        return {"docs": []}

    @app.post("/docs")
    def add_doc(body: dict) -> dict:
        return {"added": body["doc_id"]}

    assert app.handle("GET", "/docs") == (200, {"docs": []}), "GET /docs should call list_docs"
    got = app.handle("POST", "/docs", {"doc_id": "kyc-2016"})
    assert got == (200, {"added": "kyc-2016"}), f"POST /docs should call add_doc, got {got!r}"


def test_each_app_has_its_own_routes():
    """Routes registered on one App do not leak into another."""
    first, _, _ = make_app()
    second = App()
    got = second.handle("GET", "/health")
    assert got == (404, {"detail": "Not Found"}), f"a fresh App should know no routes, got {got!r}"
    assert len(first.routes) == 2, f"the first app should hold exactly 2 routes, got {len(first.routes)}"
