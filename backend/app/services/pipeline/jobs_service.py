import mimetypes
import shutil
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse
from redis.asyncio import Redis

from app.core.celery_app import celery_app
from app.core.config import settings
from app.schemas.job import Job
from app.services.pipeline.celery_tasks import generate_ad_image


async def create_job(
    job: Job, uid: str, retry: bool = False, stories_mode: bool = False
) -> dict:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        if not retry:
            await redis.delete(f"decomposer_history:{uid}")
            await redis.delete(f"copywriter_history:{uid}")
            await redis.delete(f"prepared_text:{uid}")
            await redis.delete(f"base_images:{uid}")

            base_images_path = settings.BASE_IMAGES_DIR / uid
            if base_images_path.exists():
                shutil.rmtree(base_images_path)

        languages = job.languages
        images_count = 3
        if stories_mode:
            languages = ["ru"] * 5
            images_count = 5

        task = generate_ad_image.delay(
            prompt=job.prompt,
            style=job.style,
            languages=languages,
            images_count=images_count,
            stories_mode=stories_mode,
            uid=uid,
        )
        return {"job_id": task.id}


def get_job_status(job_id: str) -> dict:
    result = celery_app.AsyncResult(job_id)
    state = result.state

    if state == "SUCCESS":
        payload = result.result or {}
        image_paths = payload.get("image_paths")
        if isinstance(image_paths, list) and image_paths:
            image_urls = [path.replace("/data", "/media") for path in image_paths]
            return {"status": "done", "image_paths": image_urls}
        return {"status": "done", "image_paths": []}

    if state in {"FAILURE", "REVOKED"}:
        return {"status": "failed", "message": str(result.result)}

    return {"status": "generating", "message": state.lower()}


def get_job_image_download(job_id: str, image_index: int = 0) -> FileResponse:
    result = celery_app.AsyncResult(job_id)
    if result.state != "SUCCESS":
        raise HTTPException(status_code=404, detail="image not available")

    payload = result.result or {}
    image_paths = payload.get("image_paths")
    image_path = None
    if isinstance(image_paths, list) and image_paths:
        if image_index < len(image_paths):
            image_path = image_paths[image_index]
        else:
            image_path = image_paths[0]

    if not image_path:
        raise HTTPException(status_code=404, detail="image not available")

    resolved_path = Path(image_path).resolve()
    if not resolved_path.is_file():
        raise HTTPException(status_code=404, detail="image not found")

    media_type, _ = mimetypes.guess_type(str(resolved_path))
    return FileResponse(
        path=str(resolved_path), media_type=media_type or "application/octet-stream"
    )
