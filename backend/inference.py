"""Routes requests to our own inference engine (engine/) when it is up.

The contract with the handler is try_stream(): it returns an iterator only once
the first token has arrived, and None for every other outcome. So None always
means nothing has reached the user, and Bedrock can still answer from scratch.
After that first token there is no clean way to restart a half-shown reply, so
failures raise and the handler refunds the prompt.
"""
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request

URL = os.environ.get('CLUSTER_URL', '').strip().rstrip('/')
API_KEY = os.environ.get('CLUSTER_API_KEY', '').strip()
# Needs the URL and key as well as the flag, so a half-configured deploy stays on
# Bedrock. https only: requests carry the API key and the user's code.
ENABLED = (
    os.environ.get('CLUSTER_ENABLED', '').strip().lower() == 'true'
    and URL.startswith('https://')
    and bool(API_KEY)
)
MODES = {m.strip() for m in os.environ.get('CLUSTER_MODES', 'hint,dsa,feedback').split(',') if m.strip()}
# chat needs the get_solution tool loop, which only the Bedrock path implements.
MODES.discard('chat')

# Only vLLM checks this. Fixed, so swapping the model never touches the Lambda.
MODEL_NAME = 'leetcoach'

HEALTH_TIMEOUT = 1
HEALTHY_TTL = 15
DOWN_TTL = 30
# Longest silence allowed, before the first token or between tokens. Also sheds load:
# a cluster too busy to start replying in this time loses the request to Bedrock.
READ_TIMEOUT = 8
PREFILL_TIMEOUT = 2
# Must leave room inside the Lambda's 60s Timeout. Being killed there skips the refund.
TOTAL_TIMEOUT = 40

# Per Lambda container, which is reused across warm invocations.
_health = {'up': False, 'until': 0.0}


class ClusterError(Exception):
    pass


def _set_health(up):
    _health['up'] = up
    _health['until'] = time.monotonic() + (HEALTHY_TTL if up else DOWN_TTL)


def is_up():
    """Cached /health probe. A cluster scaled to zero answers 503 from the load balancer."""
    if time.monotonic() < _health['until']:
        return _health['up']
    try:
        with urllib.request.urlopen(f'{URL}/health', timeout=HEALTH_TIMEOUT) as response:
            up = response.status == 200
    except Exception as e:
        print(f"Cluster health check failed: {e}")
        up = False
    _set_health(up)
    return up


def _text_deltas(response, deadline):
    """Yield text from an OpenAI-style SSE stream. Raises unless it finishes with [DONE],
    because a dropped connection otherwise looks identical to a short reply."""
    for raw in response:
        if time.monotonic() > deadline:
            raise ClusterError('reply exceeded the time limit')
        line = raw.decode('utf-8').strip()
        if not line.startswith('data:'):
            continue
        payload = line[5:].strip()
        if payload == '[DONE]':
            return
        data = json.loads(payload)
        if data.get('error'):
            raise ClusterError('engine reported an error mid-stream')
        for choice in data.get('choices') or []:
            text = (choice.get('delta') or {}).get('content')
            if text:
                yield text
    raise ClusterError('stream ended early')


def _with_first(first, rest, response):
    try:
        yield first
        yield from rest
    except Exception:
        _set_health(False)
        raise
    finally:
        response.close()


def _reuse_fields(public_chars, user_id):
    """Tells the engine what its prefix cache may reuse, and for whom. The first public_chars
    of the system prompt can be reused for anyone, the rest only for the same user. The ID is
    scrambled because the engine only has to tell users apart, not know who they are."""
    fields = {'shared_chars': public_chars}
    if user_id:
        fields['user'] = hmac.new(API_KEY.encode(), user_id.encode(), hashlib.sha256).hexdigest()
    return fields


def prefill(prompts):
    """Ask the engine to read prompts nobody has asked about yet. prompts is [(system_prompt,
    public_chars)]. Returns whether it agreed. Only a head start, so failing changes nothing
    for the user, and never marks the cluster as down."""
    if not ENABLED or not prompts or not is_up():
        return False
    try:
        for system_prompt, public_chars in prompts:
            request = urllib.request.Request(
                f'{URL}/v1/prefill',
                data=json.dumps({'messages': [{'role': 'system', 'content': system_prompt}],
                                 'shared_chars': public_chars}).encode('utf-8'),
                headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {API_KEY}'},
            )
            urllib.request.urlopen(request, timeout=PREFILL_TIMEOUT).close()
    except Exception as e:
        print(f"Prefill failed: {e}")
        return False
    return True


def try_stream(mode, system_prompt, messages, max_tokens, public_chars=0, user_id=None):
    """Text chunks from the cluster, or None if Bedrock should answer instead."""
    if not ENABLED or mode not in MODES or not is_up():
        return None

    started = time.monotonic()
    request = urllib.request.Request(
        f'{URL}/v1/chat/completions',
        data=json.dumps({
            'model': MODEL_NAME,
            'messages': [{'role': 'system', 'content': system_prompt}, *messages],
            'max_tokens': max_tokens,
            'stream': True,
            **_reuse_fields(public_chars, user_id),
        }).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {API_KEY}'},
    )
    response = None
    try:
        response = urllib.request.urlopen(request, timeout=READ_TIMEOUT)
        deltas = _text_deltas(response, started + TOTAL_TIMEOUT)
        first = next(deltas, None)
        if first is None:
            raise ClusterError('empty reply')
    except Exception as e:
        if response is not None:
            response.close()
        # A 4xx is about this request (say, too long for the context window), not
        # about the cluster, so it shouldn't push everyone else off it.
        if not (isinstance(e, urllib.error.HTTPError) and e.code < 500):
            _set_health(False)
        print(f"Cluster failed before first token, using Bedrock: mode={mode} error={e}")
        return None

    print(f"route=cluster mode={mode} ttft_ms={int((time.monotonic() - started) * 1000)}")
    return _with_first(first, deltas, response)
