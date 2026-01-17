from pathlib import Path
import asyncio

from app.core.celery_app import celery_app
from app.services.llm.service import LLMService
from app.services.layout.service import TextLayoutService
from app.services.comfy.orchestrator import GenerationOrchestrator
from app.core.logger_config import setup_logger

logger = setup_logger(__name__, prefix="workflow")

@celery_app.task(bind=True, name="generate_ad_image")
def generate_ad_image(self, prompt: str, style: str, session_id: str, **kwargs):
    job_id = self.request.id

    out_dir = Path("/data/output")
    out_dir.mkdir(parents=True, exist_ok=True)

    # сохраняем СТРОГО по job_id
    out_path = out_dir / f"{job_id}.png"

    kwargs["output_dir"] = str(out_dir)
    kwargs.setdefault("device", "cpu")

    l = LLMService()
    decomposed = asyncio.run(l.decompose(prompt))
    image_prompt = decomposed.image_prompt
    image_negative = decomposed.text_prompt
    logger.info(f"Image prompt: {image_prompt}")
    logger.info(f"Negative prompt: {image_negative}")

    copywrited = asyncio.run(
        l.copywrite(
            text_prompt = res.text_prompt,
            session_id=session_id,
        )
        )
    

    g = GenerationOrchestrator(comfyui_server="159.195.42.7:8188")
    res = g.generate(
        params={
            "prompt": image_prompt,
            "negative_prompt": "label, text",
            "scenario": style,
        },
    )
    if not res.get("is_success", False):
        raise RuntimeError(res.error or "generation failed")

    img_path = res.get("output_images")[0]
    if img_path and img_path != str(out_path):
        Path(img_path).replace(out_path)

    t = TextLayoutService()
    t.apply_text(
        image_path=str(out_path),
        text_title=copywrited.text_title,
        text_subtitle=copywrited.text_subtitle,
        text_body=copywrited.text_body,
        text_position=copywrited.text_position
    )

    return {"image_path": str(out_path)}
