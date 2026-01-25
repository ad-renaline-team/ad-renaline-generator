FROM nvidia/cuda:12.4.1-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /opt

RUN apt-get update && apt-get install -y \
    git ffmpeg libgl1 libglib2.0-0 curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY comfy/pyproject.toml comfy/uv.lock ./
RUN uv sync --frozen --no-dev --python 3.12

RUN git clone https://github.com/comfyanonymous/ComfyUI.git
RUN uv pip install -r /opt/ComfyUI/requirements.txt

COPY docker/comfyui-entrypoint.sh /opt/entrypoint.sh
RUN chmod +x /opt/entrypoint.sh

WORKDIR /opt/ComfyUI
EXPOSE 8188

ENTRYPOINT ["/opt/entrypoint.sh"]
CMD ["uv", "run", "--project", "/opt", "python", "main.py", "--listen", "0.0.0.0", "--port", "8188", "--lowvram", "--force-fp16", "--disable-cuda-malloc"]
