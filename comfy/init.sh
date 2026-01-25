#!/bin/sh
set -eu

MODEL_DIR="/opt/ComfyUI/models"
CHECKPOINTS_DIR="${MODEL_DIR}/checkpoints"
CLIP_DIR="${MODEL_DIR}/clip"
UPSCALE_DIR="${MODEL_DIR}/upscale_models"

mkdir -p "${CHECKPOINTS_DIR}" "${CLIP_DIR}" "${UPSCALE_DIR}"

download_if_missing() {
  url="$1"
  target="$2"
  if [ ! -f "${target}" ]; then
    echo "Downloading ${target}"
    curl -L -o "${target}" "${url}"
  fi
}

download_if_missing \
  "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-fp8/resolve/main/sd3.5_large_fp8_scaled.safetensors?download=true" \
  "${CHECKPOINTS_DIR}/sd3.5_large_fp8_scaled.safetensors"

download_if_missing \
  "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-fp8/resolve/main/text_encoders/clip_g.safetensors?download=true" \
  "${CLIP_DIR}/clip_g.safetensors"

download_if_missing \
  "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-fp8/resolve/main/text_encoders/clip_l.safetensors?download=true" \
  "${CLIP_DIR}/clip_l.safetensors"

download_if_missing \
  "https://huggingface.co/Comfy-Org/stable-diffusion-3.5-fp8/resolve/main/text_encoders/t5xxl_fp8_e4m3fn.safetensors?download=true" \
  "${CLIP_DIR}/t5xxl_fp8.safetensors"

download_if_missing \
  "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth" \
  "${UPSCALE_DIR}/2x-sudo-RealESRGAN.pth"

exec python3 /opt/ComfyUI/main.py \
  --listen 0.0.0.0 \
  --port 8188 \
  --lowvram \
  --force-fp16 \
  --disable-cuda-malloc
