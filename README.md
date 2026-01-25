# Telegram Ads Banner Generator

**Генератор рекламных баннеров для Telegram Ads (Хакатон, Трек 1)**  
По текстовому описанию идеи формирует 3+ вариантов баннеров **1920×1080** (16:9) с читаемым рекламным текстом.

## Обзор

Проект автоматизирует производство креативов: выделяет визуальную часть, генерирует фон, пишет рекламный текст и аккуратно накладывает его на изображение. Есть адаптация интерфейса под смартфоны.

## Ключевые возможности

- генерация нескольких вариантов из одного запроса
- LLM-логика: разбор запроса, копирайтинг, переводы
- компоновка текста с проверкой читаемости
- стили под разные категории продуктов
- локальная генерация изображений без внешних сервисов

## Демо

Проект доступен по адресам:
- http://ad-renaline.ru
- http://ad-renaline.online

## Требования

- Docker
- Docker Compose
- NVIDIA GPU с поддержкой CUDA
- 7+ GB VRAM (рекомендуется 10+ GB для стабильной генерации)
- NVIDIA драйверы и `nvidia-container-toolkit` для работы GPU в Docker

## Примечание

При первом запуске сервис может быть недоступен, пока загружаются модели.

## Быстрый старт (Docker)

```
cp .env.example .env
docker compose up --build
```

## API (основные маршруты)

- `POST /jobs/create` — создать задачу генерации
- `GET /jobs/jobs/{id}/status` — получить статус и ссылки на результаты
- `GET /jobs/jobs/{id}/download?image_index=0` — скачать изображение

## Архитектура

Проект использует очередь задач: фронтенд создает job, бэкенд ставит ее в Celery, воркер собирает баннер и сохраняет результат в общий том `/data`.

Основные компоненты:
- Frontend (React + Vite) — UI, запуск задачи и опрос статуса.
- Backend (FastAPI) — API `/jobs/*`, выдача статусов и файлов.
- Celery worker — выполнение пайплайна генерации.
- RabbitMQ — очередь задач.
- Redis — кеши промптов, текстов и истории.
- ComfyUI — генерация фонов по workflow.
- Layout service — наложение текста на изображение.
- Caddy — внешний прокси для прод-доменов.

```mermaid
flowchart TD
    A["Пользователь"] -->|"UI: промпт, стиль, языки"| B["Frontend (React + Vite)"]
    B -->|POST /jobs/create| C["Backend (FastAPI)"]
    C -->|enqueue| D["RabbitMQ (broker)"]
    D --> E["Celery worker (GenerationService)"]
    E -->|"LLM: decomposer, copywriter, translator"| F["YandexGPT"]
    E -->|"Workflow + prompts"| G["ComfyUI (Stable Diffusion)"]
    G -->|"Фон 1920x1080"| H["/data/output"]
    E -->|"Layout service (Pillow)"| H
    H -->|"Static /media"| C
    C -->|"GET /jobs/jobs/{id}/status"| B -->|"Превью + скачивание"| A
    C --- I["Redis (histories, cached text, base images)"]
```

## Команда

- vcmte — LLM, наложение текста, структурирование проекта
- NikolaKaplin — фронтенд
- khdobromir — настройка сервиса генерации изображений
- zero2630 — бэкенд и девопс (API, интеграции, инфраструктура)
