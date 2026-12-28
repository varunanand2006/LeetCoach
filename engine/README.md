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
| `engine/decode.py` | Optional: records the one-token step on the GPU and replays it |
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

Those numbers are from before the overhead work below.

**Cutting overhead**, 2026-12-28, from `benchmarks/overhead.py` on the GPU machine itself. Prompts
arrive together and share cached rules, and each has 150-300 new tokens:

| At once | First token, median | First token, last | Per token |
|---|---|---|---|
| 1 | 63 -> 57 ms | 63 -> 57 ms | 41.8 -> 37.2 ms |
| 4 | 274 -> 166 ms | 274 -> 223 ms | 44.2 -> 40.6 ms |
| 8 | 541 -> 256 ms | 541 -> 441 ms | 48.7 -> 45.2 ms |
| 16 | 612 -> 474 ms | 1087 -> 902 ms | 57.3 -> 53.9 ms |

- Most of the first-token gain comes from sending tokens after every forward pass.
- Reading new prompts in groups of up to 512 tokens is about 10% faster than one at a time. Larger
  groups make the median worse and barely help the last.
- **Recording the token step didn't pay off.** With 1 request it takes 36.2 ms per token instead of
  37.2, but with 16 it takes 64.3 instead of 53.9. The padding it needs is one cause; the rest is
  unexplained. It is off by default (`--record`).
- Peak throughput through the server didn't change: 208 tokens per second against 211. That run had
  recording on, so it understates the current default.

**The limit now is the GPU's memory speed.** Of about 35 ms of GPU work per token step with one request,
32 ms is matrix multiplications, which mostly wait for 8 GB of weights to be read. With 16 requests it
is about 36 of 50 ms, plus 6 ms to copy the KV cache's blocks together. Going much faster means
smaller weights (quantization), or getting several tokens from each pass (speculative decoding).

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

## Early prefill

When LeetCoach's side panel opens on a problem, it can tell the engine before anyone asks a
question. The engine then reads the rules and problem into the prefix cache, so the first hint only
has the user's code left to read. After each hint, the panel announces the next level.

It is only ever a head start:

- It runs when nobody is waiting for a reply, 256 tokens at a time, so a click waits for one piece at most.
- It holds no memory between pieces. A real request can take the memory, or reuse what is done so far.
- Only public text is read early, never code. The newest 16 announcements are kept, newest first.

On a laptop CPU with Qwen3-0.6B, tokens left to read fell from 219 to 127 and the median first word from
2.6 s to 1.5 s (24 hints, `inference/session_test.py`). On a GPU expect far less, because one user's
whole first token takes only 57 ms there and the model pass it can't avoid takes 36. Not measured yet.

## Server

`POST /v1/chat/completions` follows OpenAI's format, so anything written for vLLM can call it.
It needs the key in `ENGINE_API_KEY`. `/health` and `/metrics` don't. Two fields control reuse:

- `shared_chars` (our addition): how many characters of the first message are public.
- `user`: whose prompt it is. Only they can reuse the rest.

`POST /v1/prefill` takes `messages` and `shared_chars`, and answers 202 at once.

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
aws ecs update-service --cluster <EcsClusterName output> --service <service name> --force-new-deployment
aws autoscaling set-desired-capacity --auto-scaling-group-name <GpuGroupName output> --desired-capacity 1
```

**Don't skip `update-service` after a build.** ECS remembers which image `latest` meant at the last
deployment, so without it new machines quietly run the old engine.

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
8. ~~Cut the engine's overhead~~ (done, first tokens up to twice as fast)
9. **Compare with vLLM on the same GPU** (next)
10. Smaller weights through quantization, since reading them is now the limit

Later: fine-tuning.

**Tried and dropped: speculative decoding.** On the 420 saved hints, guessing from repeated text in the prompt
gives 1.1-1.2 tokens per pass, since hints average 30 tokens and rarely quote the prompt. Using
Qwen3-0.6B to guess would give about 2, an estimated 25% off the time per token for one request, but only 8 replies
were checked. That saves about 0.3 s at the end of a hint and nothing before the first word, for a second
model and a second cache.

Every step keeps the earlier tests passing. A faster engine that gives different answers is a bug.
