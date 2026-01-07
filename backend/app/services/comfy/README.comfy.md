# Comfy image generation (backend)

Этот модуль отвечает за генерацию изображений через **ComfyUI**:
- сборка workflow из JSON-шаблонов (`workflow_builder.py`);
- отправка workflow в ComfyUI и ожидание завершения (`comfyui_client.py`);
- оркестрация полного пайплайна “params → workflow → ComfyUI → результат” (`orchestrator.py`).

## Где лежат файлы

Код:
- `backend/app/services/comfy/workflow_builder.py`
- `backend/app/services/comfy/comfyui_client.py`
- `backend/app/services/comfy/orchestrator.py`

Шаблоны и артефакты:
- `configs/workflows/comfy/templates/` — **шаблоны** workflow (коммитятся)
- `configs/workflows/comfy/generated/` — **сгенерированные** workflow (runtime, обычно не коммитятся)
- `configs/workflows/comfy/params/` — **параметры генерации** (runtime, обычно не коммитятся)

Логи:
- `logs/` — файлы логов приложения (runtime, обычно не коммитятся)

## Требования

1) Запущенный ComfyUI с API (по умолчанию ожидается `127.0.0.1:8000`).
2) Наличие шаблонов workflow:
   - `configs/workflows/comfy/templates/product_template.json`
   - `configs/workflows/comfy/templates/concept_template.json`
   - `configs/workflows/comfy/templates/person_template.json`

> Важно: шаблоны должны содержать ноды `KSampler` и `SaveImage`, а текстовые энкодеры должны быть связаны с `KSampler.inputs.positive` и `KSampler.inputs.negative`.
> Builder обновляет тексты промптов и `SaveImage.filename_prefix`.

## Установка зависимостей (только comfy)

Если вы используете отдельный файл зависимостей:
```bash
pip install -r requirements.comfy
