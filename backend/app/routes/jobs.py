import json
import mimetypes
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import FileResponse

from app.schemas.job import Job
from app.services.default.tasks import generate_ad_image
from app.core.celery_app import celery_app
from app.core.redis_client import get_redis

router = APIRouter(prefix="/jobs")


@router.post("/create")
async def create_job(job: Job, uid: str = Header(..., description="session uid"), retry: bool = False):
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

    task = generate_ad_image.delay(prompt_for_llm, job.style)
    return {"job_id": task.id}



@router.get("/jobs/{job_id}/status")
def job_status(job_id: str):
    result = celery_app.AsyncResult(job_id)
    state = result.state

    if state == "SUCCESS":
        payload = result.result or {}
        image_path = payload.get("image_path")
        if image_path:
            image_url = image_path.replace("/data", "/media")
            image_urls = [image_url] * 3
            return {"status": "done", "image_url": image_url, "image_urls": image_urls}
        return {"status": "done", "message": "completed without image path"}

    if state in {"FAILURE", "REVOKED"}:
        return {"status": "failed", "message": str(result.result)}

    return {"status": "generating", "message": state.lower()}


@router.get("/jobs/{job_id}/download")
def job_image_download(job_id: str, image_index: int = Query(0, ge=0)):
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
    else:
        image_path = payload.get("image_path")

    if not image_path:
        raise HTTPException(status_code=404, detail="image not available")

    resolved_path = Path(image_path).resolve()
    if not resolved_path.is_file():
        raise HTTPException(status_code=404, detail="image not found")

    media_type, _ = mimetypes.guess_type(str(resolved_path))
    return FileResponse(path=str(resolved_path), media_type=media_type or "application/octet-stream")
