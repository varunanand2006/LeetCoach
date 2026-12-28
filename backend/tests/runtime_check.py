"""Runs the real handler inside AWS's own Lambda runtime code, against a fake Runtime API.

    docker run --rm --network none -v "${PWD}:/repo:ro" public.ecr.aws/sam/build-python3.14:latest-x86_64 python /repo/backend/tests/runtime_check.py

The streaming patch reaches into AWS's runtime, which AWS updates without notice. When a new
version passed one more argument, the process crashed after every reply for days. Users still got
their answers, so only the logs showed it. Run this after changing the patch or the Python version.
"""
import http.server
import json
import os
import subprocess
import sys
import threading

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUESTS = 3
# Newer runtimes than the one in the Docker image pass a fourth argument, as production's did.
NEWER_RUNTIME = '''
import runtime_client
from awslambdaric.lambda_runtime_client import LambdaRuntimeClient
LambdaRuntimeClient.post_invocation_result = lambda self, invoke_id, result, content_type="", *rest: (
    runtime_client.post_invocation_result(invoke_id, result.encode(), content_type, "invocation"))
'''
START = "import sys; from awslambdaric.__main__ import main; main(['', 'lambda_function.handler'])"
replies, errors, done = [], [], threading.Event()


class RuntimeAPI(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    sent = 0

    def log_message(self, *args):
        pass

    def do_GET(self):
        if RuntimeAPI.sent == REQUESTS:
            done.set()
            threading.Event().wait(30)  # a real Lambda freezes here until the next request
            return
        RuntimeAPI.sent += 1
        # No Authorization header, so the handler answers without calling Google or AWS.
        body = json.dumps({'headers': {}, 'body': '{}'}).encode()
        self.send_response(200)
        for name, value in {'Lambda-Runtime-Aws-Request-Id': f'request-{RuntimeAPI.sent}',
                            'Lambda-Runtime-Invocation-Id': f'invocation-{RuntimeAPI.sent}',
                            'Lambda-Runtime-Deadline-Ms': '9999999999999',
                            'Lambda-Runtime-Invoked-Function-Arn': 'arn:aws:lambda:us-east-1:0:function:test',
                            'Content-Type': 'application/json', 'Content-Length': str(len(body))}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.headers.get('Transfer-Encoding') == 'chunked':
            data = b''
            while size := int(self.rfile.readline(), 16):
                data += self.rfile.read(size)
                self.rfile.readline()
            self.rfile.readline()
        else:
            data = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        (replies if self.path.endswith('/response') else errors).append((self.path, data.decode()))
        self.send_response(202)
        self.send_header('Content-Length', '0')
        self.end_headers()


def check(name, setup):
    RuntimeAPI.sent = 0
    replies.clear(), errors.clear(), done.clear()
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), RuntimeAPI)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    process = subprocess.Popen(
        [sys.executable, '-c', setup + START], cwd=BACKEND,
        env={**os.environ, 'AWS_LAMBDA_RUNTIME_API': f'127.0.0.1:{server.server_port}', 'PYTHONPATH': BACKEND,
             'AWS_DEFAULT_REGION': 'us-east-1', 'PYTHONDONTWRITEBYTECODE': '1'})
    while not done.wait(0.2) and process.poll() is None:
        pass
    alive = process.poll() is None
    process.kill()
    ok = alive and len(replies) == REQUESTS and not errors and all('unauthorized' in text for _, text in replies)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: answered {len(replies)} of {REQUESTS} requests, "
          f"{'still running' if alive else 'then crashed'}, {len(errors)} errors reported", flush=True)
    return ok


passed = [check('runtime in this image', ''), check('newer runtime', NEWER_RUNTIME)]
# The fake API still has a request waiting, like a real idle Lambda, so don't wait for its threads.
os._exit(not all(passed))
