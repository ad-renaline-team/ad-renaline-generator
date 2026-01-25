import json
import mimetypes
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

from app.core.celery_app import celery_app
from app.core.config import settings
from app.core.redis_client import get_redis
from app.schemas.job import Job
from app.services.pipeline.celery_tasks import generate_ad_image


async def create_job(job: Job, uid: str, retry: bool = False, stories_mode: bool = False) -> dict:
    redis = get_redis()
    history_key = f"llm_history:{uid}"
    history: list[str] = []

    if retry:
        raw_history = await redis.get(history_key)
        if raw_history:
            try:
                history = json.loads(raw_history)
            except json.JSONDecodeError:
                history = []
    else:
        await redis.delete(history_key)

    history.append(job.prompt)
    await redis.set(history_key, json.dumps(history, ensure_ascii=False))

    prompt_for_llm = job.prompt
    if retry:
        prompt_for_llm = "\n\n".join(history)

    languages = job.languages
    images_count = 3
    if stories_mode:
        languages = ["ru"] * 5
        images_count = 5
    task = generate_ad_image.delay(
        prompt=prompt_for_llm,
        style=job.style,
        languages=languages,
        images_count=images_count,
        stories_mode=stories_mode,
    )
    return {"job_id": task.id}


def get_job_status(job_id: str) -> dict:
    result = celery_app.AsyncResult(job_id)
    state = result.state

    if state == "SUCCESS":
        payload = result.result or {}
        image_paths = payload.get("image_paths")
        if isinstance(image_paths, list) and image_paths:
            base_dir = str(Path(settings.OUTPUT_IMAGES_DIR).resolve())
            image_urls = []
            for path in image_paths:
                normalized = str(Path(path).resolve())
                if normalized.startswith(base_dir):
                    image_urls.append(normalized.replace(base_dir, "/media", 1))
                else:
                    image_urls.append(path)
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
    return FileResponse(path=str(resolved_path), media_type=media_type or "application/octet-stream")
