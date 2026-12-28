"""Runs a real server with the tiny model, including what happens when things go wrong."""
import contextlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
import uvicorn

from engine.engine import Engine
from engine.server import create_app

KEY = {"Authorization": "Bearer secret"}
# Shared, because each new client spends half a second loading certificates.
CLIENT = httpx.Client(verify=False)


class FakeTokenizer:
    """One token per character, to fit the tiny model's vocabulary."""
    stop_ids = frozenset()

    def encode_shared(self, messages, public_chars):
        text = "".join(m["content"] for m in messages)
        return [ord(c) % 128 for c in text], min(public_chars, len(messages[0]["content"]))

    def decode(self, ids):
        return "".join(chr(0x100 + i) for i in ids)


class Server:
    def __init__(self, url, engine):
        self.url, self.engine, self.delay, self.crash = url, engine, 0, False

    def body(self, content="hello", **extra):
        return {"messages": [{"role": "user", "content": content}], "max_tokens": 10, "temperature": 0, **extra}

    def post(self, content="hello", headers=KEY, **extra):
        return CLIENT.post(f"{self.url}/v1/chat/completions", json=self.body(content, **extra), headers=headers, timeout=20)

    def stream(self, content="hello", **extra):
        body = self.body(content, stream=True, stream_options={"include_usage": True}, **extra)
        return CLIENT.stream("POST", f"{self.url}/v1/chat/completions", json=body, headers=KEY, timeout=20)

    def wait_until(self, condition, seconds=5):
        deadline = time.time() + seconds
        while not condition():
            assert time.time() < deadline, "timed out"
            time.sleep(0.01)

    def metric(self, name):
        for line in CLIENT.get(f"{self.url}/metrics").text.splitlines():
            if line.startswith(name + " "):
                return float(line.split()[1])
        raise AssertionError(f"no metric {name}")


@contextlib.contextmanager
def serve(model, max_waiting=32, stop_ids=(), **engine_options):
    engine = Engine(model, **{"cache_tokens": 4000, **engine_options})
    tokenizer = FakeTokenizer()
    tokenizer.stop_ids = stop_ids
    app = create_app(engine, tokenizer, "secret", max_waiting=max_waiting, max_prompt_tokens=500)
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    handle = Server(f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}", engine)

    def interfere(module, args):
        time.sleep(handle.delay)
        if handle.crash:
            raise RuntimeError("out of memory")
    hook = model.register_forward_pre_hook(interfere)
    try:
        yield handle
    finally:
        hook.remove()
        server.should_exit = True
        thread.join(10)
        assert not thread.is_alive(), "the server didn't shut down"


@pytest.fixture
def server(ours):
    with serve(ours) as handle:
        yield handle


def expected_text(model, content, count):
    engine = Engine(model, cache_tokens=4000)
    tokenizer = FakeTokenizer()
    request = engine.submit(tokenizer.encode_shared([{"content": content}], 0)[0], count)
    while not engine.idle:
        engine.step()
    return tokenizer.decode(request.output)


def read_events(response):
    data = [line[6:] for line in response.iter_lines() if line.startswith("data: ")]
    return [json.loads(d) if d != "[DONE]" else d for d in data]


def test_stream(server, ours):
    with server.stream() as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        events = read_events(response)
    assert events[-1] == "[DONE]"
    choices = [c for e in events[:-1] for c in e["choices"]]
    assert "".join(c["delta"].get("content", "") for c in choices) == expected_text(ours, "hello", 10)
    assert [c["finish_reason"] for c in choices if c["finish_reason"]] == ["length"]
    assert events[-2]["usage"]["prompt_tokens"] == 5 and events[-2]["usage"]["completion_tokens"] == 10


def test_tokens_arrive_one_by_one(server):
    server.delay = 0.05
    times = []
    with server.stream() as response:
        for line in response.iter_lines():
            if '"content": "' in line:
                times.append(time.perf_counter())
    assert times[-1] - times[0] > 0.3


def test_first_words_do_not_wait_for_other_prompts(server):
    """Two prompts that need the same missing text are read one after the other."""
    server.delay = 0.2

    def first_word(content):
        with server.stream(content, shared_chars=40) as response:
            for line in response.iter_lines():
                if '"content": "' in line and '"role"' not in line:
                    return time.perf_counter()

    with server.stream("busy", max_tokens=1000) as busy, ThreadPoolExecutor(2) as pool:
        lines = busy.iter_lines()
        next(lines)
        times = list(pool.map(first_word, ["p" * 40 + "a", "p" * 40 + "b"]))
    assert abs(times[0] - times[1]) > 0.1


def test_prefill(server):
    """The panel opens, then someone asks. Only the public part may be read early."""
    def prefill(shared_chars, headers=KEY):
        body = {"messages": [{"role": "system", "content": "p" * 48 + "secret" * 8}], "shared_chars": shared_chars}
        return CLIENT.post(f"{server.url}/v1/prefill", json=body, headers=headers).status_code

    assert prefill(48, headers={}) == 401 and prefill(0) == 422
    assert prefill(48) == 202
    server.wait_until(lambda: server.metric("engine_prefilled_tokens_total") == 48)
    assert server.metric("engine_prompt_tokens_total") == 0
    reply = server.post("p" * 48 + "code", shared_chars=48).json()
    assert reply["usage"]["prompt_tokens_details"]["cached_tokens"] == 48


def test_whole_reply(server, ours):
    reply = server.post().json()
    assert reply["choices"][0]["message"]["content"] == expected_text(ours, "hello", 10)
    assert reply["choices"][0]["finish_reason"] == "length"
    assert reply["usage"] == {"prompt_tokens": 5, "completion_tokens": 10, "total_tokens": 15,
                              "prompt_tokens_details": {"cached_tokens": 0}}


def test_stop_token_and_ignore_eos(ours):
    text = expected_text(ours, "hello", 10)
    stop = ord(text[4]) - 0x100
    with serve(ours, stop_ids={stop}) as server:
        choice = server.post().json()["choices"][0]
        assert choice["finish_reason"] == "stop" and choice["message"]["content"] == text[:text.index(text[4])]
        assert server.post(ignore_eos=True).json()["choices"][0]["message"]["content"] == text


def test_many_users_at_once(server, ours):
    prompts = [f"question {i} " * (i + 1) for i in range(12)]
    with ThreadPoolExecutor(12) as pool:
        replies = list(pool.map(lambda p: server.post(p, max_tokens=20).json(), prompts))
    for prompt, reply in zip(prompts, replies):
        assert reply["choices"][0]["message"]["content"] == expected_text(ours, prompt, 20)


def test_key_is_required(server):
    for headers in ({}, {"Authorization": "Bearer wrong"}, {"Authorization": "secret"}):
        assert server.post(headers=headers).status_code == 401
    assert CLIENT.get(f"{server.url}/health").status_code == 200
    assert CLIENT.get(f"{server.url}/docs").status_code == 404


@pytest.mark.parametrize("change", [
    {"messages": []}, {"max_tokens": 0}, {"temperature": 9}, {"top_p": 0}, {"shared_chars": -1},
    {"messages": [{"role": "root", "content": "x"}]}, {"messages": [{"role": "user", "content": "x" * 501}]}])
def test_bad_requests(server, change):
    response = CLIENT.post(f"{server.url}/v1/chat/completions", json=server.body() | change, headers=KEY)
    assert response.status_code in (400, 422)
    assert server.post().status_code == 200


def test_reply_that_could_never_fit(ours):
    with serve(ours, cache_tokens=64) as server:
        assert server.post(max_tokens=100).status_code == 400
        assert server.post().status_code == 200


def test_sharing_between_users(server):
    rules, code = "r" * 40, "c" * 40

    def cached(user, **extra):
        return server.post(rules + code, user=user, **extra).json()["usage"]["prompt_tokens_details"]["cached_tokens"]
    assert cached("ana", shared_chars=40) == 0
    assert cached("ben", shared_chars=40) == 32  # the rules, not Ana's identical code
    assert cached("ana", shared_chars=40) == 64
    assert cached("eve") == 0  # doesn't say what is public, so shares nothing


def test_overload_is_refused_up_front(ours):
    with serve(ours, max_waiting=1, max_batch=1) as server:
        server.delay = 0.02
        with ThreadPoolExecutor(6) as pool:
            codes = sorted(pool.map(lambda _: server.post(max_tokens=30).status_code, range(6)))
        assert codes[0] == 200 and codes[-1] == 429 and set(codes) == {200, 429}
        assert server.metric("engine_refused_total") == codes.count(429)
        assert server.post().status_code == 200


def test_leaving_mid_reply_frees_the_engine(server):
    server.delay = 0.02
    with server.stream(max_tokens=1000) as response:
        lines = response.iter_lines()
        next(lines)
        assert server.engine.scheduler.running
    server.wait_until(lambda: server.engine.idle)
    assert server.engine.pool.free_blocks == server.engine.pool.num_blocks


@pytest.mark.parametrize("stream", [True, False])
def test_leaving_before_the_first_token(ours, stream):
    with serve(ours, max_batch=1) as server:
        server.delay = 0.02
        with server.stream("first", max_tokens=150) as response:
            lines = response.iter_lines()  # dropping this would close the connection
            next(lines)
            with pytest.raises(httpx.ReadTimeout):
                CLIENT.post(f"{server.url}/v1/chat/completions", json=server.body(stream=stream), headers=KEY, timeout=0.3)
            server.wait_until(lambda: not server.engine.scheduler.waiting, 1)
            assert server.engine.scheduler.running, "someone else's reply was cancelled"


def test_leaving_a_whole_reply(server):
    server.delay = 0.02
    with pytest.raises(httpx.ReadTimeout):
        CLIENT.post(f"{server.url}/v1/chat/completions", json=server.body(max_tokens=1000), headers=KEY, timeout=0.3)
    server.wait_until(lambda: server.engine.idle)


def test_crash_mid_reply(server):
    server.delay = 0.02
    with server.stream(max_tokens=500) as response:
        lines = response.iter_lines()
        next(lines)
        server.crash = True
        rest = [line for line in lines if line]
    assert "error" in json.loads(rest[-1][6:]) and "data: [DONE]" not in rest
    assert CLIENT.get(f"{server.url}/health").status_code == 503
    assert server.post().status_code == 503


def test_crash_before_the_first_token(server):
    server.crash = True
    assert server.post(stream=True).status_code == 503


def test_metrics(server):
    server.post("m" * 40, shared_chars=40)
    server.post("m" * 40, shared_chars=40)
    assert server.metric("engine_prompt_tokens_total") == 80
    assert server.metric("engine_reused_tokens_total") == 32
    assert server.metric("engine_generated_tokens_total") == 20
    assert server.metric("engine_first_token_seconds_count") == 2
    assert server.metric("engine_running") == 0
