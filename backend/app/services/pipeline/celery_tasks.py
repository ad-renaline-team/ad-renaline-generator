from pathlib import Path

from app.core.celery_app import celery_app
from app.core.config import settings
from app.services.comfy.orchestrator import GenerationOrchestrator
from app.services.pipeline.generation_orchestrator import GenerationService
from app.services.pipeline.dto import GenerateRequest
from app.services.layout.service import TextLayoutService
from app.services.llm.service import LLMService


@celery_app.task(bind=True, name="generate_ad_image")
def generate_ad_image(
    self,
    prompt: str,
    style: str,
    languages: list[str] | None = None,
    images_count: int = 3,
    stories_mode: bool = False,
    **kwargs,
):
    job_id = self.request.id

    out_dir = Path(settings.OUTPUT_IMAGES_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)

    # гарантируем выход в /data/output
    kwargs["output_dir"] = str(out_dir)
    kwargs.setdefault("device", "cpu")

    service = GenerationService(
        llm=LLMService(),
        orchestrator=GenerationOrchestrator(comfyui_server=settings.COMFYUI_SERVER),
        layout=TextLayoutService(fonts_folder=settings.FONTS_FOLDER),
        out_dir=out_dir,
    )
    result = service.generate(
        GenerateRequest(
            prompt=prompt,
            style=style,
            languages=languages,
            images_count=images_count,
            output_prefix=job_id,
            stories_mode=stories_mode,
        )
    )

    return {"image_path": result.image_paths[0], "image_paths": result.image_paths}
