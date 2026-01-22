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
- `backend/workflows/comfy/templates/` — **шаблоны** workflow 
- `backend/workflows/comfy/generated/` — **сгенерированные** workflow (runtime)
- `backend/workflows/comfy/params/` — **параметры генерации** (runtime)

Логи:
- `logs/` — файлы логов приложения (runtime)

## Требования

1) Запущенный ComfyUI с API (по умолчанию ожидается `127.0.0.1:8188`).
2) Наличие шаблонов workflow:
   - `backend/workflows/comfy/templates/product_template.json`
   - `backend/workflows/comfy/templates/concept_template.json`
   - `backend/workflows/comfy/templates/person_template.json`

> Важно: шаблоны должны содержать ноды `KSampler` и `SaveImage`, а текстовые энкодеры должны быть связаны с `KSampler.inputs.positive` и `KSampler.inputs.negative`.
> Builder обновляет тексты промптов и `SaveImage.filename_prefix`.

## Установка зависимостей (только comfy)

```bash
pip install -r requirements.comfy.txt
```

## Img2img вариации (последовательно, без batch)

Модуль поддерживает последовательные img2img-вариации без увеличения batch size.
Используйте `GenerationOrchestrator.generate_variations(...)` с параметрами:
- `init_image_path`: локальный путь к выбранному изображению
- `variants`: количество вариаций (по умолчанию: 3)
- `denoise`: сила вариации (по умолчанию: 0.4)

Требования:
- ComfyUI должен принимать загрузку изображений (endpoint по умолчанию: `/upload/image`)
- Шаблоны `*_img2img_template.json` должны содержать `LoadImage` и `VAEEncode`
