"""Serves the engine over HTTP, using the same chat API as OpenAI and vLLM.

    uv run python -m engine.server
"""
import argparse
import asyncio
import contextlib
import hmac
import json
import os
import time
import uuid
from typing import Annotated, Literal

import torch
import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, Field

from engine.engine import Engine
from engine.tokenizer import TextStream, Tokenizer
from engine.weights import DEV_MODEL, download, load_model
from engine.worker import EngineFailed, Overloaded, Worker

MODEL_NAME = "leetcoach"


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class StreamOptions(BaseModel):
    include_usage: bool = False


class PrefillRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)
    shared_chars: int = Field(gt=0)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)
    max_tokens: int = Field(512, ge=1)
    # Qwen's recommended settings for replies without thinking.
    temperature: float = Field(0.7, ge=0, le=2)
    top_p: float = Field(0.8, gt=0, le=1)
    stream: bool = False
    stream_options: StreamOptions = StreamOptions()
    ignore_eos: bool = False
    # Whose prompt this is. Only this user can reuse the private part of it.
    user: str | None = None
    # Ours, not OpenAI's: how many characters of the first message anyone may reuse.
    shared_chars: int = Field(0, ge=0)


class Metrics:
    def __init__(self, engine):
        self.registry = CollectorRegistry()
        self._engine, self._preemptions, self._prefilled = engine, 0, 0
        make = {"registry": self.registry}
        self.requests = Counter("engine_requests", "Finished requests", ["reason"], **make)
        self.prompt = Counter("engine_prompt_tokens", "Prompt tokens received", **make)
        self.reused = Counter("engine_reused_tokens", "Prompt tokens served from the prefix cache", **make)
        self.generated = Counter("engine_generated_tokens", "Tokens generated", **make)
        self.preemptions = Counter("engine_preemptions", "Requests paused for lack of memory", **make)
        self.prefilled = Counter("engine_prefilled_tokens", "Prompt tokens read before anyone asked", **make)
        self.refused = Counter("engine_refused", "Requests turned away while overloaded", **make)
        self.running = Gauge("engine_running", "Requests generating now", **make)
        self.waiting = Gauge("engine_waiting", "Requests in the queue", **make)
        self.free = Gauge("engine_free_blocks", "KV cache blocks available", **make)
        self.first_token = Histogram(
            "engine_first_token_seconds", "Wait for the first token, inside the server",
            buckets=(.05, .1, .2, .3, .4, .5, .75, 1, 1.5, 2, 3, 5, 8, 15, 30), **make)
        self.step()

    def step(self):
        scheduler = self._engine.scheduler
        self.running.set(len(scheduler.running))
        self.waiting.set(len(scheduler.waiting))
        self.free.set(self._engine.pool.free_blocks)
        self.preemptions.inc(scheduler.preemptions - self._preemptions)
        self._preemptions = scheduler.preemptions
        self.prefilled.inc(self._engine.prefilled_tokens - self._prefilled)
        self._prefilled = self._engine.prefilled_tokens

    def finish(self, request):
        self.requests.labels(request.finish_reason).inc()
        self.prompt.inc(request.prompt_length)
        self.reused.inc(request.reused)
        self.generated.inc(len(request.output))


def create_app(engine, tokenizer, api_key, max_waiting=32, max_prompt_tokens=8192, max_reply_tokens=2048):
    metrics = Metrics(engine)
    worker = Worker(engine, max_waiting, metrics.step, metrics.first_token.observe, metrics.finish)

    @contextlib.asynccontextmanager
    async def lifespan(app):
        worker.start()
        yield
        await asyncio.to_thread(worker.stop)

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    def check_key(authorization: Annotated[str, Header()] = ""):
        if not hmac.compare_digest(authorization.encode(), f"Bearer {api_key}".encode()):
            raise HTTPException(401, "wrong or missing API key")

    @app.get("/health")
    def health():
        # After a crash this stays 503, so the load balancer stops sending traffic and ECS
        # replaces the container.
        return Response(status_code=503 if worker.failed else 200)

    # Without a key, because it only holds totals. The load balancer keeps it off the internet.
    @app.get("/metrics")
    def show_metrics():
        return Response(generate_latest(metrics.registry), media_type="text/plain; version=0.0.4")

    # Ours, not OpenAI's. Answers at once, because the work waits until the engine is idle.
    @app.post("/v1/prefill", dependencies=[Depends(check_key)], status_code=202)
    async def prefill(body: PrefillRequest):
        if worker.failed:
            raise HTTPException(503, "the engine crashed")
        prompt, shared = tokenizer.encode_shared([m.model_dump() for m in body.messages], body.shared_chars)
        if shared > max_prompt_tokens:
            raise HTTPException(400, f"the prompt is {shared} tokens, the limit is {max_prompt_tokens}")
        worker.prefill(prompt[:shared])  # never the private part
        return {}

    @app.post("/v1/chat/completions", dependencies=[Depends(check_key)])
    async def chat(body: ChatRequest, http: Request):
        if worker.failed:
            raise HTTPException(503, "the engine crashed")
        messages = [m.model_dump() for m in body.messages]
        prompt, shared = tokenizer.encode_shared(messages, body.shared_chars)
        if len(prompt) > max_prompt_tokens:
            raise HTTPException(400, f"the prompt is {len(prompt)} tokens, the limit is {max_prompt_tokens}")

        reply = worker.submit(
            prompt_ids=prompt, max_new_tokens=min(body.max_tokens, max_reply_tokens),
            stop_ids=() if body.ignore_eos else tokenizer.stop_ids, shared_length=shared, owner=body.user,
            temperature=body.temperature, top_p=body.top_p)
        watcher = asyncio.create_task(cancel_on_disconnect(http, reply))
        try:
            # Wait for the first token before answering at all. Until then a failure can still
            # be a proper HTTP error, which tells LeetCoach it's safe to ask Bedrock instead.
            first = await reply.next_token()
        except Exception as error:
            watcher.cancel()
            if isinstance(error, Overloaded):
                metrics.refused.inc()
                raise HTTPException(429, str(error))
            if isinstance(error, ValueError):
                raise HTTPException(400, str(error))
            if isinstance(error, EngineFailed):
                raise HTTPException(503, str(error))
            raise
        except asyncio.CancelledError:
            watcher.cancel()
            reply.cancel()
            raise

        pieces = read_text(reply, first, tokenizer, watcher)
        head = {"id": f"chatcmpl-{uuid.uuid4().hex}", "created": int(time.time()), "model": MODEL_NAME}
        if body.stream:
            events = stream_events(pieces, reply, head, body.stream_options.include_usage)
            return StreamingResponse(events, media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
        try:
            text = "".join([piece async for piece in pieces])
        except EngineFailed as error:
            raise HTTPException(503, str(error))
        return head | {
            "object": "chat.completion", "usage": usage(reply.request),
            "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                         "finish_reason": reply.request.finish_reason}]}

    return app


async def cancel_on_disconnect(http, reply):
    while (await http.receive())["type"] != "http.disconnect":
        pass
    reply.cancel()


async def read_text(reply, token, tokenizer, watcher):
    """Yield the reply's text. However this ends, the engine stops working on the request."""
    text = TextStream(tokenizer)
    try:
        while token is not None:
            if piece := text.add(token):
                yield piece
            token = await reply.next_token()
        if piece := text.finish():
            yield piece
    finally:
        watcher.cancel()
        reply.cancel()  # does nothing if the request already finished


async def stream_events(pieces, reply, head, include_usage):
    def event(data):
        return f"data: {json.dumps(data)}\n\n"

    def chunk(delta, finish_reason=None):
        return event(head | {"object": "chat.completion.chunk", "choices": [
            {"index": 0, "delta": delta, "finish_reason": finish_reason}]})

    async with contextlib.aclosing(pieces):
        yield chunk({"role": "assistant", "content": ""})
        try:
            async for piece in pieces:
                yield chunk({"content": piece})
        except EngineFailed as error:
            # Too late for an HTTP error. No [DONE] either, so this can't pass for a full reply.
            yield event({"error": {"message": str(error)}})
            return
        yield chunk({}, reply.request.finish_reason)
        if include_usage:
            yield event(head | {"object": "chat.completion.chunk", "choices": [], "usage": usage(reply.request)})
        yield "data: [DONE]\n\n"


def usage(request):
    return {
        "prompt_tokens": request.prompt_length,
        "completion_tokens": len(request.output),
        "total_tokens": len(request.tokens),
        "prompt_tokens_details": {"cached_tokens": request.reused},
    }


def main():
    cuda = torch.cuda.is_available()
    parser = argparse.ArgumentParser(description="Serve the LeetCoach engine.")
    parser.add_argument("--model", default=DEV_MODEL)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--device", default="cuda" if cuda else "cpu")
    parser.add_argument("--dtype", choices=["bfloat16", "float32"], default="bfloat16" if cuda else "float32")
    parser.add_argument("--cache-tokens", type=int, default=16_000, help="size of the KV cache")
    parser.add_argument("--max-batch", type=int, default=16, help="requests generating at once")
    parser.add_argument("--max-waiting", type=int, default=32, help="requests queued before refusing more")
    parser.add_argument("--no-prefix-cache", action="store_true", help="recompute every prompt, for benchmarks")
    parser.add_argument("--group-tokens", type=int, default=512, help="new prompt tokens to read in one pass")
    parser.add_argument("--record", action="store_true", help="replay the token step as a CUDA graph")
    parser.add_argument("--pin", help="JSON list of system prompt beginnings to keep cached forever")
    args = parser.parse_args()
    key = os.environ.get("ENGINE_API_KEY", "")
    if not key:
        if args.host != "127.0.0.1":
            parser.error("set ENGINE_API_KEY before listening on anything but 127.0.0.1")
        key = "local"
        print("No ENGINE_API_KEY set, so the key is 'local'.")

    folder = download(args.model)
    tokenizer = Tokenizer(folder)
    model = load_model(folder, getattr(torch, args.dtype), args.device)
    engine = Engine(model, args.cache_tokens, max_batch=args.max_batch, prefix_cache=not args.no_prefix_cache,
                    record_decode=args.record,
                    max_group_tokens=args.group_tokens)
    if args.pin and not args.no_prefix_cache:
        with open(args.pin, encoding="utf-8") as f:
            for text in json.load(f):
                ids, shared = tokenizer.encode_shared([{"role": "system", "content": text}], len(text))
                engine.pin(ids[:shared])
        print(f"Pinned {len(engine.pool.pinned)} blocks.")
    if engine.decode:
        engine.decode.record_all()
        print("Recorded the token step.")
    # Starts listening only now, so a health check can't pass before the model is ready.
    uvicorn.run(create_app(engine, tokenizer, key, args.max_waiting), host=args.host, port=args.port,
                timeout_graceful_shutdown=60, access_log=False)


if __name__ == "__main__":
    main()
