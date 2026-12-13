from challenge import RAGDOCS, dependencies, start_order


def raises_value_error(fn):
    try:
        fn()
    except ValueError as exc:
        return str(exc)
    except Exception as exc:  # the wrong kind of error
        raise AssertionError(f"expected ValueError, got {type(exc).__name__}: {exc}")
    return None


def test_no_depends_on_means_no_dependencies():
    """A service without depends_on waits for nothing: an empty dict."""
    got = dependencies({"image": "qdrant/qdrant"})
    assert got == {}, f"expected {{}}, got {got!r}"


def test_list_form_means_service_started():
    """The short form, a list of names, waits only for each container to start."""
    got = dependencies({"depends_on": ["qdrant", "fastpath"]})
    want = {"qdrant": "service_started", "fastpath": "service_started"}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_dict_form_keeps_the_condition():
    """The long form keeps each condition, and a missing condition means service_started."""
    got = dependencies(RAGDOCS["api"])
    want = {"qdrant": "service_started", "fastpath": "service_healthy"}
    assert got == want, f"expected {want!r}, got {got!r}"
    got = dependencies({"depends_on": {"db": {}}})
    assert got == {"db": "service_started"}, f"an empty options dict should default to service_started, got {got!r}"


def test_lesson_stack_starts_the_api_last():
    """For the lesson's stack the order is fastpath, qdrant, api."""
    got = start_order(RAGDOCS)
    assert got == ["fastpath", "qdrant", "api"], (
        f"api waits for both others; fastpath comes before qdrant alphabetically. Got {got!r}"
    )


def test_independent_services_are_alphabetical():
    """Services with no dependencies come out in alphabetical order, whatever order the dict lists them in."""
    got = start_order({"web": {}, "cache": {}, "db": {}})
    assert got == ["cache", "db", "web"], f"expected ['cache', 'db', 'web'], got {got!r}"


def test_a_chain_runs_from_the_bottom_up():
    """a needs b, b needs c: the order is c, b, a even though a sorts first."""
    services = {"a": {"depends_on": ["b"]}, "b": {"depends_on": ["c"]}, "c": {}}
    got = start_order(services)
    assert got == ["c", "b", "a"], f"expected ['c', 'b', 'a'], got {got!r}"


def test_ready_services_start_before_later_letters():
    """As soon as a service's dependencies have started it competes alphabetically with the rest."""
    services = {
        "worker": {"depends_on": {"queue": {"condition": "service_healthy"}}},
        "queue": {},
        "api": {"depends_on": ["db"]},
        "db": {},
        "zeta": {},
    }
    got = start_order(services)
    assert got == ["db", "api", "queue", "worker", "zeta"], (
        f"expected ['db', 'api', 'queue', 'worker', 'zeta'], got {got!r}"
    )
    assert "depends_on" in services["worker"], "do not change the services you were given"


def test_unknown_dependency_is_an_error():
    """Depending on a service that is not defined raises ValueError naming it."""
    message = raises_value_error(lambda: start_order({"api": {"depends_on": ["fastpth"]}}))
    assert message is not None, "expected ValueError for a dependency that is not a service"
    assert "fastpth" in message, f"the message should name the missing service 'fastpth', got {message!r}"


def test_a_cycle_is_an_error_not_a_hang():
    """Two services that wait for each other raise ValueError instead of looping for ever."""
    services = {"a": {"depends_on": ["b"]}, "b": {"depends_on": ["a"]}, "c": {}}
    message = raises_value_error(lambda: start_order(services))
    assert message is not None, "expected ValueError for a dependency cycle (a needs b, b needs a)"
