FROM nvidia/cuda:12.4.1-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /opt

RUN apt-get update && apt-get install -y \
    git python3 python3-venv python3-pip ffmpeg libgl1 libglib2.0-0 curl \
  && rm -rf /var/lib/apt/lists/*

COPY requirements.comfy.txt /opt/requirements.comfy.txt
COPY init.sh /opt/init.sh

RUN git clone https://github.com/comfyanonymous/ComfyUI.git
WORKDIR /opt/ComfyUI

RUN python3 -m pip install --upgrade pip \
 && pip install -r /opt/requirements.comfy.txt
RUN chmod +x /opt/init.sh

EXPOSE 8188

CMD ["/opt/init.sh"]
