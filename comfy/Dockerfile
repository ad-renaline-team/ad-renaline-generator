FROM nvidia/cuda:12.4.1-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /opt

RUN apt-get update && apt-get install -y \
    git python3 python3-venv python3-pip ffmpeg libgl1 libglib2.0-0 curl \
  && rm -rf /var/lib/apt/lists/*

RUN git clone https://github.com/comfyanonymous/ComfyUI.git
WORKDIR /opt/ComfyUI

RUN python3 -m pip install --upgrade pip \
 && pip install -r requirements.txt

RUN pip uninstall -y torch torchvision torchaudio || true \
 && pip install --upgrade --index-url https://download.pytorch.org/whl/cu121 torch torchvision torchaudio

RUN mkdir -p /opt/ComfyUI/models/checkpoints \
    /opt/ComfyUI/models/clip \
    /opt/ComfyUI/models/upscale_models \
 && curl -L -o /opt/ComfyUI/models/checkpoints/sd3.5_large_fp8_scaled.safetensors \
    "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-fp8/resolve/main/sd3.5_large_fp8_scaled.safetensors?download=true" \
 && curl -L -o /opt/ComfyUI/models/clip/clip_g.safetensors \
    "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-fp8/resolve/main/text_encoders/clip_g.safetensors?download=true" \
 && curl -L -o /opt/ComfyUI/models/clip/clip_l.safetensors \
    "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-fp8/resolve/main/text_encoders/clip_l.safetensors?download=true" \
 && curl -L -o /opt/ComfyUI/models/clip/t5xxl_fp8 \
    "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-fp8/resolve/main/text_encoders/t5xxl_fp8_e4m3fn.safetensors?download=true" \
 && curl -L -o /opt/ComfyUI/models/upscale_models/RealESRGAN_x2plus.pth \
    "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth"

EXPOSE 8188

CMD ["python3", "main.py", "--listen", "0.0.0.0", "--port", "8188", "--lowvram", "--force-fp16", "--disable-cuda-malloc"]
