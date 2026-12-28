# LeetCoach Engine

An LLM inference engine written from scratch in PyTorch to serve
[LeetCoach](../README.md). Most of a LeetCoach prompt is text
that other requests share, and the engine is built around reusing that work.

**Status:** a streaming server that runs many requests together and reuses common prompt
text. Runs Qwen3-4B on an AWS GPU, but not yet for real users.

## Setup

Run everything from this `engine/` folder.

```
uv sync
uv run pytest
```

```
uv run pytest --real                                # also checks the real Qwen3-0.6B
uv run python -m engine "What is a hash map?"       # ask it something
uv run python -m engine.server                      # serve it at http://127.0.0.1:8000
```

## Layout

| File | What it does |
|---|---|
| `engine/model.py` | Qwen3's forward pass |
| `engine/engine.py` | The loop: runs every active request one token at a time |
| `engine/scheduler.py` | Decides who runs, who waits, and who holds which memory |
| `engine/decode.py` | Records the one-token step on the GPU and replays it |
| `engine/cache.py` | The KV cache, split into 16-token blocks that requests can share |
| `engine/sampling.py` | Picks each next token, using temperature and top-p |
| `engine/worker.py` | Runs the engine on its own thread and passes tokens to the server |
| `engine/server.py` | The HTTP API: streaming, API key, limits and metrics |
| `engine/generate.py` | One reply at a time, with an uncached reference version |
| `engine/weights.py`, `config.py`, `tokenizer.py` | Loading the model and formatting chats |
| `tests/` | Compares every layer with Hugging Face's Qwen3, and cached output with uncached |
| `benchmarks/` | Measures what each feature saves |

`transformers` is only the tests' answer key. The engine never imports it.

## Results on a GPU

Qwen3-4B on one NVIDIA L4 (g6.xlarge), 2026-12-27, with synthetic LeetCoach traffic.

**Time to first token, measured inside the engine**, 11 to 64 requests per row:

| Requests in flight | No prefix cache, mean | With prefix cache, mean | Under 500 ms with it |
|---|---|---|---|
| 1 | 139 ms | 71 ms | 100% |
| 4 | 475 ms | 275 ms | 100% |
| 8 | 825 ms | 562 ms | 31% |

**Throughput** peaks at about 210 tokens per second. One request alone gets a token every 41 ms.

**The GPU read 25-45% busy.** That includes idle gaps between requests, so the true share under load
is higher, but it pointed at the engine's own overhead. These numbers are from before the changes in
"Cutting overhead" below, which haven't run on a GPU yet.

**Startup** takes about 5 minutes from no machine. Memory use is 17 of 23 GB.

**Hints**, on the 420 cases in `finetune/`, scored by script only:

| | Haiku 4.5 | Qwen3-4B |
|---|---|---|
| Names a technique it shouldn't | 18 (4%) | 40 (10%) |
| The same, Practice mode only (180 cases) | 2 (1%) | 22 (12%) |
| Shows forbidden code | 0 | 3 |

## Results on a laptop

Qwen3-0.6B in float32 on a laptop CPU (Core Ultra 7 155U). The laptop's speed drifts
between runs, so treat these as rough.

**KV cache**, time per new token over two runs of `benchmarks/kv_cache.py`:

| Prompt | No cache | With KV cache | Speedup |
|---|---|---|---|
| 100 tokens | 404-661 ms | 82-90 ms | 5-7x |
| 650 tokens, an average LeetCoach prompt | 3.7-4.5 s | 104-152 ms | 24-43x |

The first token takes about as long either way, because the whole prompt still has to be
read once. Prefix caching addresses that.

**Prefix caching**, on LeetCoach's own prompts, from `benchmarks/prefix_cache.py`:

- 63% of prompt tokens are reused, over 500 requests from 500 different users in four languages,
  with the rules pinned. The pinned rules take 12% of the cache planned for the GPU. The rules name
  the language, so each language needs its own copy.
- Time to first token, one request at a time over 12 requests:

| Prefix cache | Median | Slowest |
|---|---|---|
| Off | 5.87 s | 7.07 s |
| On | 3.10 s | 3.48 s |

The requests are synthetic, drawn from 200 problems. More users on the same problem would
raise the reuse, and longer code would lower it.

**Continuous batching**, eight requests arriving together, median of three rounds of
`benchmarks/batching.py`:

| Batch limit | Tokens per second | First token, median | First token, slowest |
|---|---|---|---|
| 1 (no batching) | 8.8 | 10.6 s | 19.8 s |
| 4 | 17.4 | 5.2 s | 8.0 s |
| 8 | 20.8 | 5.1 s | 5.1 s |

**Cutting overhead**, old code against new:

| | Before | After |
|---|---|---|
| Operations per token step, 8 requests, 36 layers | 3,246 | 1,768 |
| CPU time for that step, with almost no math in it | 15.5 ms | 13.9-14.9 ms |
| Eight prompts at once, median first token (two rounds) | 10.1 s, 13.4 s | 5.0 s, 5.6 s |
| The same, last first token | 10.1 s, 13.4 s | 9.6 s, 10.5 s |

The first-token gain comes from sending tokens after every forward pass. Reading prompts in small
groups showed no clear gain over one at a time on this CPU, so the group size (`--group-tokens`)
still has to be tuned on a GPU. Recording the token step only happens on a GPU, so its gain is
unmeasured. `--no-recording` turns it off for comparison.

## How a step works

1. **Grow:** give each running request memory for its next token. If the pool is empty, pause
   the newest request, free its blocks, and recompute it later.
2. **Decode:** one forward pass produces one token for every running request.
3. **Admit:** start waiting requests, first come first served, while memory and the batch have room.
4. **Prefill:** read the part of each new prompt that isn't cached, which also produces its first token.
   Short ones are read in small groups. Prompts missing the same text go in different groups, so the
   second can reuse what the first computed.

Tokens are sent after each forward pass, not at the end of the step.

## Who can reuse what

Every full block has a key made from its tokens and the key before it, so a match means the
whole text up to that point is identical.

- **Public text** (the first `shared_length` tokens: rules and problem) can be reused by anyone.
- **Everything after it** (the user's code and the reply) can only be reused by the same `owner`.
  Reuse makes a reply start sooner, so sharing code would let one user test whether someone
  else had written something.
- **Pinned text** (the rules) is computed at startup and never evicted. The rest is evicted least
  recently used first, starting from the end of a sequence.

Requests share nothing unless they say what is public.

## Server

`POST /v1/chat/completions` follows OpenAI's format, so anything written for vLLM can call it.
It needs the key in `ENGINE_API_KEY`. `/health` and `/metrics` don't. Two fields control reuse:

- `shared_chars` (our addition): how many characters of the first message are public.
- `user`: whose prompt it is. Only they can reuse the rest.

How it behaves when something goes wrong:

- **Before the first token**, every failure is an HTTP error: 429 when too many requests are
  waiting, 503 after a crash. LeetCoach can then safely ask Bedrock instead.
- **After the first token**, the stream ends with an error and no `[DONE]`, so a broken reply
  can't pass for a finished one.
- **If the user leaves**, the request is cancelled and its memory freed.
- **After a crash**, `/health` answers 503 so the container gets replaced.

Chat tags such as `<|im_start|>` inside a message are read as plain text. Otherwise a user's code
could imitate a message from LeetCoach.

`--pin rules.json` takes a JSON list of system prompt beginnings to keep cached.
`python inference/export_rules.py`, run from the repo root, writes LeetCoach's.

## Running on AWS

`inference/template.yaml` is a separate stack: a private load balancer, up to two GPU machines,
and a CodeBuild project that builds `engine/Dockerfile` from GitHub. It starts with no GPUs.

```
aws cloudformation deploy --template-file inference/template.yaml --stack-name leetcoach-inference --capabilities CAPABILITY_IAM
aws codebuild start-build --project-name <EngineBuildName output>
aws autoscaling set-desired-capacity --auto-scaling-group-name <GpuGroupName output> --desired-capacity 1
```

A GPU costs about $0.85 an hour until the desired capacity is back at 0.

Updating a stack keeps its old parameter values, even when a default in the template changes.
Pass anything that should change with `--parameter-overrides`.

- `Runtime=vllm` runs vLLM with the same model on the same GPU, as the benchmark reference.
- `PrefixCaching=false` turns prefix caching off for either one.
- PyTorch is pinned to a CUDA 13.0 build, because that's what the GPU machine's driver provides.

To try the container without a GPU, from the repo root:

```
docker build -f engine/Dockerfile -t leetcoach-engine .
python inference/local_check.py --image leetcoach-engine
```

## Roadmap

1. ~~One request, running correctly~~ (done)
2. ~~KV cache, block pool and continuous batching~~ (done)
3. ~~Prefix cache, with the rules and modes pinned~~ (done)
4. ~~Streaming server~~ (done)
5. ~~Connect LeetCoach, with Bedrock as the fallback~~ (works locally, switched off in production)
6. Scheduler that favors requests with the least uncached text, with a waiting limit
7. ~~Run on the GPU~~ (done)
8. ~~Cut the engine's overhead~~ (written and tested on a CPU, not yet confirmed on a GPU)
9. **Confirm that on the GPU and compare with vLLM** (next)

Later: early prefill when the side panel opens, and fine-tuning.

Every step keeps the earlier tests passing. A faster engine that gives different answers is a bug.
