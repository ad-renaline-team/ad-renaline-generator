import json
from pathlib import Path

from fastapi import APIRouter

from app.schemas.job import Job
from app.services.default.tasks import generate_ad_image
from app.core.redis_client import get_redis

router = APIRouter(prefix="/jobs")


@router.post("/create")
async def create_job(job: Job, uid: str, retry: bool = False):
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
    image_path = Path("/data/output") / f"{job_id}.png"
    if image_path.exists():
        return {"status": "done", "image_url": f"/media/output/{job_id}.png"}
    return {"status": "generating", "message": "generating"}
