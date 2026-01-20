from pathlib import Path
import asyncio

from app.core.celery_app import celery_app
from app.services.llm.service import LLMService
from app.services.layout.service import TextLayoutService
from app.core.logger_config import setup_logger
from app.core.config import settings

logger = setup_logger(__name__, prefix="workflow")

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

    l = LLMService()
    decomposed = asyncio.run(l.decompose(prompt))
    image_prompt = decomposed.image_prompt
    image_negative = decomposed.image_negative
    text_prompt = decomposed.text_prompt or ""
    logger.info(f"Image prompt: {image_prompt}")
    logger.info(f"Negative prompt: {image_negative}")
    logger.info(f"Text prompt: {text_prompt}")

    g = GenerationOrchestrator(comfyui_server="159.195.42.7:8188")
    res = g.generate(
        params={
            "prompt": image_prompt,
            "negative_prompt": image_negative or "label, text",
            "scenario": style,
        },
    )

    if not res.get("is_success", False):
        raise RuntimeError(res.error or "generation failed")

    img_path = res.get("output_images")[0]

    # если генератор сам сохранил под другим именем — переименуем
    if img_path and img_path != str(out_path):
        Path(img_path).replace(out_path)

    layout = TextLayoutService(fonts_folder=settings.FONTS_FOLDER)
    if text_prompt.strip():
        copywriter_result, _ = asyncio.run(l.copywrite(text_prompt))
        text_title = copywriter_result.text_title or ""
        text_subtitle = copywriter_result.text_subtitle or ""
        text_body = copywriter_result.text_body or ""
        text_position = copywriter_result.text_position
    else:
        logger.info("Empty text_prompt; using placeholder copy")
        text_title = "Sample Title"
        text_subtitle = "Sample Subtitle"
        text_body = "Sample body text."
        text_position = "center bottom"

    try:
        layout.apply_text(
            image_path=str(out_path),
            text_title=text_title,
            text_subtitle=text_subtitle,
            text_body=text_body,
            text_position=text_position,
            output_path=str(out_path),
        )
    except ValueError:
        logger.info("No text returned from copywriter; skipping layout")

    return {"image_path": str(out_path)}
