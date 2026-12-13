import asyncio
import inspect
import threading

from challenge import Block, CallResult, Listing, ToolRegistry, ToolSpec, _bridge, run_with_mcp


class FakeClient:
    """An async stand-in for the MCP client. It records the thread each call ran on."""

    def __init__(self):
        self.calls = []
        self.threads = []

    async def list_tools(self):
        await asyncio.sleep(0)
        return Listing(tools=[
            ToolSpec("find_files", "List files matching a glob.",
                     {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object"}),
            ToolSpec("search_docs", None, {"type": "object"}),
        ])

    async def call_tool(self, name, args):
        self.calls.append((name, args))
        self.threads.append(threading.get_ident())
        await asyncio.sleep(0)
        if name == "search_docs" and not 1 <= args.get("k", 5) <= 20:
            return CallResult([Block("text", f"k must be between 1 and 20, got {args['k']}")], is_error=True)
        if name == "find_files":
            return CallResult([Block("text", "clean/fema-2024.json\nclean/kyc-2016.json")])
        return CallResult([Block("text", "[1] KYC Direction, 2016 (kyc-2016#3) score=0.91")])


def run(coro):
    """Run a coroutine with a 5 second safety net, so a deadlock fails instead of hanging."""
    async def guarded():
        return await asyncio.wait_for(coro, timeout=5)
    return asyncio.run(guarded())


def test_run_with_mcp_is_a_coroutine_and_bridge_is_not():
    """run_with_mcp is async, and _bridge returns an ordinary blocking function."""
    assert inspect.iscoroutinefunction(run_with_mcp), "run_with_mcp must be declared with async def"

    async def main():
        call = _bridge(FakeClient(), asyncio.get_running_loop(), "find_files")
        assert callable(call), f"_bridge must return a function, got {call!r}"
        assert not inspect.iscoroutinefunction(call), "the bridged function must be a plain def: the agent cannot await"
    run(main())


def test_agent_result_comes_back():
    """The blocking agent calls an MCP tool through the registry and its return value is returned."""
    client = FakeClient()

    def agent(registry):
        return registry.call("find_files", {"pattern": "clean/*.json"})

    got = run(run_with_mcp(client, ToolRegistry(), agent, timeout=0.5))
    want = ("clean/fema-2024.json\nclean/kyc-2016.json", True)
    assert got == want, (f"expected the agent's return value {want!r}, got {got!r}. "
                         "A TimeoutError here means the agent ran on the event loop's thread: use asyncio.to_thread")
    assert client.calls == [("find_files", {"pattern": "clean/*.json"})], f"the client saw {client.calls!r}"


def test_tools_are_registered_like_local_ones():
    """Both tools are registered, with '' for a missing description and no $schema key."""
    registry = ToolRegistry()
    run(run_with_mcp(FakeClient(), registry, lambda r: None))
    assert registry.names() == ["find_files", "search_docs"], f"expected both tools, the registry has {registry.names()!r}"
    assert registry.get("search_docs").description == "", "a None description should become ''"
    assert registry.get("find_files").input_schema == {"type": "object"}, \
        f"the '$schema' key should be dropped, got {registry.get('find_files').input_schema!r}"


def test_agent_and_client_run_on_different_threads():
    """The agent runs on a worker thread while call_tool runs on the event loop's thread."""
    client = FakeClient()
    seen = {}

    def agent(registry):
        seen["agent"] = threading.get_ident()
        return registry.call("search_docs", {"query": "KYC", "k": 1})

    async def main():
        seen["loop"] = threading.get_ident()
        return await run_with_mcp(client, ToolRegistry(), agent, timeout=0.5)

    got = run(main())
    assert got[1] is True, f"the tool call should succeed, got {got!r}"
    assert seen["agent"] != seen["loop"], "the agent ran on the event loop's thread: use asyncio.to_thread"
    assert client.threads == [seen["loop"]], "call_tool must run on the event loop's thread: use run_coroutine_threadsafe"


def test_error_result_becomes_not_ok():
    """An is_error result reaches the agent as ('error: RuntimeError: ...', False)."""
    def agent(registry):
        return registry.call("search_docs", {"query": "KYC", "k": 99})

    got = run(run_with_mcp(FakeClient(), ToolRegistry(), agent, timeout=0.5))
    want = ("error: RuntimeError: k must be between 1 and 20, got 99", False)
    assert got == want, f"expected {want!r}, got {got!r}"


def test_several_calls_in_one_run():
    """An agent can make several calls, each reaching its own tool in order."""
    client = FakeClient()

    def agent(registry):
        return [registry.call("find_files", {"pattern": "*"})[1],
                registry.call("search_docs", {"query": "KYC"})[1],
                registry.call("search_docs", {"query": "KYC", "k": 0})[1]]

    got = run(run_with_mcp(client, ToolRegistry(), agent, timeout=0.5))
    assert got == [True, True, False], f"expected [True, True, False], got {got!r}"
    assert [name for name, _ in client.calls] == ["find_files", "search_docs", "search_docs"], \
        f"each bridge must call its own tool, the client saw {client.calls!r}"


def test_calling_on_the_loop_thread_times_out():
    """A bridged call made on the event loop's own thread deadlocks, and the timeout turns that into an error."""
    client = FakeClient()

    async def main():
        registry = ToolRegistry()
        await run_with_mcp(client, registry, lambda r: None, timeout=0.05)
        # Wrong on purpose: a blocking call on the loop's own thread.
        got = registry.call("find_files", {"pattern": "*.toml"})
        await asyncio.sleep(0)
        return got

    got = run(main())
    assert got == ("error: TimeoutError: ", False), \
        f"expected ('error: TimeoutError: ', False) after the 0.05 s timeout, got {got!r}. Pass timeout to future.result()"
