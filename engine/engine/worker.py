import asyncio
import queue
import threading
import time


class Overloaded(Exception):
    """Too many requests are already waiting."""


class EngineFailed(Exception):
    """The engine crashed and can't run anything."""


class Reply:
    """One request's connection between the web server and the engine thread."""

    def __init__(self, worker, **request):
        self.arguments = request
        self.request = None
        self.started = time.perf_counter()
        self._worker = worker
        self._loop = asyncio.get_running_loop()
        self._events = asyncio.Queue()

    def _send(self, event):
        # Called on the engine thread. asyncio queues only work from their own loop.
        try:
            self._loop.call_soon_threadsafe(self._events.put_nowait, event)
        except RuntimeError:
            pass  # the server has shut down

    async def next_token(self):
        """The next token ID, or None once the reply is finished. Raises if it failed."""
        event = await self._events.get()
        if isinstance(event, Exception):
            raise event
        return event

    def cancel(self):
        self._worker.inbox.put(("cancel", self))


class Worker:
    """Runs the engine on its own thread, so GPU work never freezes the web server.

    Only this thread touches the engine. Everyone else goes through the inbox.
    """

    def __init__(self, engine, max_waiting, on_step=lambda: None, on_first_token=lambda seconds: None,
                 on_finish=lambda request: None):
        self.engine = engine
        self.max_waiting = max_waiting
        self.inbox = queue.SimpleQueue()
        self.failed = False
        self._on_step, self._on_first_token, self._on_finish = on_step, on_first_token, on_finish
        self._active = {}  # the engine's request -> our Reply
        self._thread = threading.Thread(target=self._run, name="engine", daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self.inbox.put(("stop", None))
        self._thread.join()

    def submit(self, **request):
        """Queue a request, with Engine.submit's arguments. Must be called from an event loop."""
        reply = Reply(self, **request)
        self.inbox.put(("submit", reply))
        return reply

    def prefill(self, prefix_ids):
        """Read a public prefix ahead of time, when the engine has nothing better to do."""
        self.inbox.put(("prefill", prefix_ids))

    def _run(self):
        try:
            while self._read_inbox():
                # Send tokens after every forward pass instead of at the end of the step, which
                # can go on to read several other people's prompts.
                for produced in self.engine.advance():
                    for request, token in produced:
                        reply = self._active[request]
                        if len(request.output) == 1:
                            self._on_first_token(time.perf_counter() - reply.started)
                        reply._send(token)
                    self._close_finished()
                self._on_step()
        except Exception as error:
            self._fail(error)

    def _read_inbox(self):
        """Handle everything that has arrived. Sleeps while there's nothing to run."""
        while True:
            try:
                action, reply = self.inbox.get(block=self.engine.idle)
            except queue.Empty:
                return True
            if action == "stop":
                self._end_all(EngineFailed("the server is shutting down"))
                return False
            if action == "cancel":
                if reply.request is not None:
                    self.engine.cancel(reply.request)
                    self._close_finished()
                    self._on_step()
            elif action == "prefill":
                self.engine.prefill(reply)
            elif len(self.engine.scheduler.waiting) >= self.max_waiting:
                reply._send(Overloaded("too many requests are waiting"))
            else:
                try:
                    reply.request = self.engine.submit(**reply.arguments)
                    self._active[reply.request] = reply
                except ValueError as error:
                    reply._send(error)

    def _close_finished(self):
        for request in [r for r in self._active if r.finish_reason]:
            self._active.pop(request)._send(None)
            self._on_finish(request)

    def _fail(self, error):
        # Set before draining, so a request sent after this point is refused by the server.
        self.failed = True
        print(f"engine crashed: {type(error).__name__}: {error}", flush=True)
        self._end_all(EngineFailed("the engine crashed"))
        while True:
            action, reply = self.inbox.get()
            if action == "stop":
                return
            if action == "submit":
                reply._send(EngineFailed("the engine crashed"))

    def _end_all(self, error):
        for reply in self._active.values():
            reply._send(error)
        self._active.clear()
