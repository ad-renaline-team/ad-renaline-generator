# Telegram Ads Banner Generator

**Генератор рекламных баннеров для Telegram Ads (Хакатон, Трек 1)**

Инструмент принимает текстовое описание рекламной идеи и автоматически генерирует готовые баннеры формата **1920×1080** (16:9) с интегрированным текстом на русском или английском языке.

## Архитектура

```mermaid
flowchart TD
    A["Пользователь"] -->|"Ввод описания рекламы + язык/стиль"| B["`Frontend\nReact + Vite`"]
    B -->|POST /generate| C["`Backend\nFastAPI`"]
    C --> D["`Prompt Splitter & Text Generator\nЛокальная LLM`"]
    D -->|Промпт для фона| E["`Image Generator`"]
    D -->|"Рекламный текст"| F["`Composer\nPillow / OpenCV`"]
    E -->|"3 варианта фона 1920x1080"| F
    F -->|"Наложение текста Композиция + читаемость"| G["`Готовые баннеры\nМинимум 3 варианта`"]
    G --> C --> B -->|Превью + скачивание| A
    style A fill:#BBDEFB,stroke:#1976D2
    style B fill:#F8BBD0,stroke:#EC407A
    style C fill:#C8E6C9,stroke:#4CAF50
    style D fill:#FFCCBC,stroke:#FF5722
    style E fill:#B2DFDB,stroke:#009688
    style F fill:#E1BEE7,stroke:#9C27B0
    style G fill:#BBDEFB,stroke:#1976D2
```

## Структура репозитория

```
.
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── models/
│   │   ├── routes/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── comfy/
│   │   │   ├── default/
│   │   │   ├── layout/
│   │   │   └── llm/
│   │   ├── db.py
│   │   └── main.py
│   ├── .dockerignore
│   ├── .python-version
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── README.md
│   └── uv.lock
│
├── configs/
│   ├── workflows/
│   │   └── comfy/
│   └── nginx.conf
│
├── data/
│   ├── models/
│   └── output/
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.ts
│
├── result/
│
├── .env.example
├── .gitattributes
├── .gitignore
├── docker-compose.yml
├── LICENSE
├── README.md
└── requirements.txt
```
## Локальная генерация изображений (Diffusers POC)

В проекте реализован минимальный proof-of-concept для локальной генерации изображений с использованием Stable Diffusion через библиотеку diffusers.

Реализация предназначена для интеграции в backend и не использует ComfyUI или внешние сервисы.

### Требования

Python 3.9+

Зависимости из файла `requirements.txt`

### Установка зависимостей:

```
pip install -r requirements.txt
```

### Локальный запуск
```
python -m backend.app.services.comfy.generator
```

Во время выполнения скрипт генерирует изображение на основе текстового prompt.

### Результат

Сгенерированные изображения сохраняются в:
```
data/output/
```
#### Примечания

- Это минимальный POC для локального тестирования.

- Логика генерации реализована в виде переиспользуемого сервиса и может быть интегрирована в FastAPI в дальнейшем.

- Модели загружаются автоматически через Hugging Face и не хранятся в репозитории.