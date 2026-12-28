# Build from the repo root, because LeetCoach's rules come from backend/:
#   docker build -f engine/Dockerfile -t leetcoach-engine .

# Docker Hub limits anonymous pulls, which breaks builds inside AWS. This is the same image.
#
# This stage writes the rules to preload, taken from the same code that writes LeetCoach's prompts.
FROM public.ecr.aws/docker/library/python:3.13-slim AS rules
RUN pip install --no-cache-dir boto3
WORKDIR /repo
COPY backend/ backend/
COPY inference/ inference/
RUN python inference/export_rules.py --out /rules.json

FROM public.ecr.aws/docker/library/python:3.13-slim
WORKDIR /app
# Before the code, so changing the engine doesn't download PyTorch again.
COPY engine/pyproject.toml engine/uv.lock engine/.python-version ./
RUN --mount=from=ghcr.io/astral-sh/uv:0.11.0,source=/uv,target=/bin/uv \
    --mount=type=cache,target=/root/.cache/uv \
    UV_LINK_MODE=copy uv sync --locked --no-dev --no-install-project --compile-bytecode
COPY engine/engine/ engine/
COPY --from=rules /rules.json .

# HF_HOME is a folder on the GPU machine, so a restarted container finds the model already there.
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 HF_HOME=/models PYTORCH_ALLOC_CONF=expandable_segments:True
EXPOSE 8000
ENTRYPOINT ["python", "-m", "engine.server", "--host", "0.0.0.0", "--pin", "rules.json"]
