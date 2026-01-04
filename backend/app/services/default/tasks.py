from app.core.celery_app import celery_app
from pathlib import Path

@celery_app.task(bind=True, name="generate_ad_image")
def generate_ad_image(self, prompt: str, **kwargs):
    # импорт внутри функции, чтобы backend не тянул torch
    from app.services.comfy.generator import generate_image

    job_id = self.request.id

    out_dir = Path("/data/output")
    out_dir.mkdir(parents=True, exist_ok=True)

    # сохраняем СТРОГО по job_id
    out_path = out_dir / f"{job_id}.png"

    # гарантируем выход в /data/output
    kwargs["output_dir"] = str(out_dir)
    kwargs.setdefault("device", "cpu")

    res = generate_image(prompt=prompt, **kwargs)

    if not res.success:
        raise RuntimeError(res.error or "generation failed")

    # если генератор сам сохранил под другим именем — переименуем
    if res.image_path and res.image_path != str(out_path):
        Path(res.image_path).replace(out_path)

    return {"image_path": str(out_path)}
