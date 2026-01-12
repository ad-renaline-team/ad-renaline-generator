from app.core.celery_app import celery_app
from pathlib import Path

@celery_app.task(bind=True, name="generate_ad_image")
def generate_ad_image(self, prompt: str, style: str, **kwargs):
    # импорт внутри функции, чтобы backend не тянул torch
    from app.services.comfy.orchestrator import GenerationOrchestrator

    job_id = self.request.id

    out_dir = Path("/data/output")
    out_dir.mkdir(parents=True, exist_ok=True)

    # сохраняем СТРОГО по job_id
    out_path = out_dir / f"{job_id}.png"

    # гарантируем выход в /data/output
    kwargs["output_dir"] = str(out_dir)
    kwargs.setdefault("device", "cpu")

    g = GenerationOrchestrator(comfyui_server="159.195.42.7:8188")
    res = g.generate(
        params={
            "prompt": prompt,
            "negative_prompt": "label, text",
            "scenario": style,
        },
    )

    if not res.get("is_success", False):
        raise RuntimeError(res.error or "generation failed")

    img_path = res.get("output_images")[0]

    # если генератор сам сохранил под другим именем — переименуем
    if img_path and img_path != str(out_path):
        Path(img_path).replace(out_path)

    return {"image_path": str(out_path)}
