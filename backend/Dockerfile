FROM python:3.11-slim

WORKDIR /backend

ARG REQUIREMENTS=requirements.api.txt

COPY ${REQUIREMENTS} /backend/requirements.txt
RUN pip install --no-cache-dir -r /backend/requirements.txt

COPY . /backend
