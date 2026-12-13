from challenge import BATCH, HTTPStatusError, _embed_remote, _rerank_remote, embed

URL = "http://localhost:8001"


class FakeService:
    """Plays the Rust service: records every request and answers like the fake models."""

    def __init__(self, status=200, scores=None):
        self.requests = []
        self.status = status
        self.scores = scores

    def __call__(self, url, payload):
        self.requests.append((url, payload))
        if self.status != 200:
            return self.status, {"error": "model failed"}
        if url.endswith("/embed"):
            return 200, {"vectors": [[float(len(t)), 1.0] for t in payload["texts"]]}
        if self.scores is not None:
            return 200, {"scores": self.scores}
        return 200, {"scores": [float(len(d)) for d in payload["documents"]]}


def local_model(texts):
    return [[-1.0, -1.0] for _ in texts]


def refuse_local(texts):
    raise AssertionError("the local model was called")


def refuse_post(url, payload):
    raise AssertionError(f"an HTTP request was made to {url}")


def test_embed_remote_posts_texts_to_embed():
    """A small list is one POST to {base_url}/embed with {"texts": [...]}, and the vectors come back."""
    service = FakeService()
    got = _embed_remote(URL, ["What is the fee?", "per transaction"], service)
    assert service.requests == [(URL + "/embed", {"texts": ["What is the fee?", "per transaction"]})], (
        f"expected one request to {URL}/embed with the texts, got {service.requests!r}"
    )
    assert got == [[16.0, 1.0], [15.0, 1.0]], f"expected the service's vectors in order, got {got!r}"


def test_embed_remote_batches_by_64():
    """150 texts go out as three requests of 64, 64 and 22, and 150 vectors come back in order."""
    texts = ["x" * (i + 1) for i in range(150)]
    service = FakeService()
    got = _embed_remote(URL, texts, service)
    sizes = [len(payload["texts"]) for _, payload in service.requests]
    assert sizes == [BATCH, BATCH, 22], f"expected request sizes [64, 64, 22], got {sizes!r}"
    assert len(got) == 150, f"expected 150 vectors, got {len(got)}"
    assert [v[0] for v in got] == [float(i + 1) for i in range(150)], "the vectors are not in the order of the texts"


def test_embed_remote_raises_on_a_500():
    """A 500 from the service raises HTTPStatusError instead of returning something."""
    service = FakeService(status=500)
    try:
        got = _embed_remote(URL, ["a"], service)
    except HTTPStatusError:
        return
    except Exception as exc:
        raise AssertionError(f"expected HTTPStatusError, got {type(exc).__name__}: {exc}")
    raise AssertionError(f"a 500 must raise HTTPStatusError; instead the function returned {got!r}")


def test_rerank_remote_returns_scores_in_order():
    """One POST to {base_url}/rerank with query and documents returns one score per document."""
    service = FakeService()
    got = _rerank_remote(URL, "late fee", ["aa", "bbbb", "c"], service)
    assert service.requests == [(URL + "/rerank", {"query": "late fee", "documents": ["aa", "bbbb", "c"]})], (
        f"expected one request to {URL}/rerank, got {service.requests!r}"
    )
    assert got == [2.0, 4.0, 1.0], f"expected [2.0, 4.0, 1.0], got {got!r}"


def test_rerank_remote_raises_on_a_400():
    """A 400 (for example an empty query) raises HTTPStatusError."""
    try:
        got = _rerank_remote(URL, " ", ["a"], FakeService(status=400))
    except HTTPStatusError:
        return
    except Exception as exc:
        raise AssertionError(f"expected HTTPStatusError, got {type(exc).__name__}: {exc}")
    raise AssertionError(f"a 400 must raise HTTPStatusError; instead the function returned {got!r}")


def test_rerank_remote_checks_the_number_of_scores():
    """Two scores for three documents raise ValueError: the contract is one score per document."""
    service = FakeService(scores=[0.9, 0.1])
    try:
        got = _rerank_remote(URL, "fee", ["a", "b", "c"], service)
    except ValueError:
        return
    except Exception as exc:
        raise AssertionError(f"expected ValueError, got {type(exc).__name__}: {exc}")
    raise AssertionError(f"3 documents and 2 scores must raise ValueError; got {got!r}")


def test_embed_uses_local_without_embed_url():
    """With no EMBED_URL (or an empty one) the local model is used and no request is made."""
    got = embed(["a", "b"], {}, refuse_post, local_model)
    assert got == [[-1.0, -1.0], [-1.0, -1.0]], f"expected the local model's vectors, got {got!r}"
    got = embed(["a"], {"EMBED_URL": ""}, refuse_post, local_model)
    assert got == [[-1.0, -1.0]], f"an empty EMBED_URL means 'not set'; expected local vectors, got {got!r}"


def test_embed_uses_the_service_with_embed_url():
    """With EMBED_URL set the vectors come from the service and the local model is never loaded."""
    service = FakeService()
    got = embed(["abc"], {"EMBED_URL": URL}, service, refuse_local)
    assert got == [[3.0, 1.0]], f"expected the service's vector [[3.0, 1.0]], got {got!r}"
    assert service.requests[0][0] == URL + "/embed", f"expected a request to {URL}/embed, got {service.requests!r}"


def test_embed_of_nothing_touches_nothing():
    """An empty list returns [] without calling the service or the local model."""
    got = embed([], {"EMBED_URL": URL}, refuse_post, refuse_local)
    assert got == [], f"expected [], got {got!r}"


def test_embed_fails_loudly_when_the_service_is_down():
    """If the request fails, the error reaches the caller. There is no quiet fall-back to the local model."""
    def down(url, payload):
        raise ConnectionError("[Errno 111] Connection refused")

    try:
        got = embed(["a"], {"EMBED_URL": URL}, down, refuse_local)
    except ConnectionError:
        return
    except AssertionError:
        raise AssertionError(
            "the local model was used after the service failed. That mixes vectors from two models in one index; let the error through."
        )
    raise AssertionError(f"expected the ConnectionError to propagate, but embed returned {got!r}")
