from challenge import STACK, who_answers


def test_host_reaches_a_published_port():
    """From your laptop, http://localhost:8001 reaches fastpath because the port is published."""
    got = who_answers("http://localhost:8001/health", "host", STACK)
    assert got == "fastpath", f"8001:8001 publishes fastpath on host port 8001; expected 'fastpath', got {got!r}"


def test_host_uses_the_host_side_of_the_mapping():
    """With "8080:8000" the laptop reaches the API on 8080, and nothing answers it on 8000."""
    got = who_answers("http://localhost:8080/ask", "host", STACK)
    assert got == "api", f"the left number of '8080:8000' is the host port; expected 'api', got {got!r}"
    got = who_answers("http://localhost:8000/ask", "host", STACK)
    assert got is None, f"8000 is the container side; the host does not see it. Expected None, got {got!r}"


def test_container_reaches_a_service_by_name():
    """From the api container, http://fastpath:8001 reaches fastpath."""
    got = who_answers("http://fastpath:8001/embed", "api", STACK)
    assert got == "fastpath", f"service names are hostnames on the compose network; expected 'fastpath', got {got!r}"


def test_localhost_inside_a_container_is_that_container():
    """The lesson's broken setting: from api, http://localhost:8001 reaches nobody."""
    got = who_answers("http://localhost:8001/embed", "api", STACK)
    assert got is None, (
        f"inside the api container, localhost is the api container, and it does not listen on 8001. "
        f"Expected None, got {got!r}"
    )


def test_a_container_can_call_itself_on_localhost():
    """A health check inside the api container calls http://localhost:8000 and reaches the api."""
    got = who_answers("http://localhost:8000/health", "api", STACK)
    assert got == "api", f"api listens on container port 8000; expected 'api', got {got!r}"


def test_containers_use_the_container_port():
    """Between containers the right number of "8080:8000" counts: api:8000 works, api:8080 does not."""
    got = who_answers("http://api:8000/search", "fastpath", STACK)
    assert got == "api", f"expected 'api' on its container port 8000, got {got!r}"
    got = who_answers("http://api:8080/search", "fastpath", STACK)
    assert got is None, f"8080 exists only on the host; between containers nothing listens there. Got {got!r}"


def test_host_does_not_know_service_names():
    """From your laptop, http://fastpath:8001 reaches nobody: service names exist only inside the network."""
    got = who_answers("http://fastpath:8001/health", "host", STACK)
    assert got is None, f"expected None, got {got!r}"


def test_unknown_names_and_closed_ports_answer_none():
    """A hostname that is not a service, or a port nobody listens on, gives None."""
    got = who_answers("http://redis:6379", "api", STACK)
    assert got is None, f"redis is not in the stack; expected None, got {got!r}"
    got = who_answers("http://fastpath:8000", "api", STACK)
    assert got is None, f"fastpath listens on 8001, not 8000; expected None, got {got!r}"
    got = who_answers("http://localhost:9999", "host", STACK)
    assert got is None, f"no service publishes host port 9999; expected None, got {got!r}"
