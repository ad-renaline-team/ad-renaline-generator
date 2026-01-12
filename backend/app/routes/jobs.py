from uuid import uuid4
import asyncio
from pathlib import Path

from fastapi import APIRouter
from celery.result import AsyncResult

from app.schemas.job import Job
from app.core.celery_app import celery_app
from app.services.default.tasks import generate_ad_image

router = APIRouter(prefix="/jobs")


@router.post("/create")
async def create_job(job: Job):
    task = generate_ad_image.delay(job.prompt, job.style)
    return {"job_id": task.id}



@router.get("/jobs/{job_id}/status")
def job_status(job_id: str):
    image_path = Path("/data/output") / f"{job_id}.png"
    if image_path.exists():
        return {"status": "done", "image_url": f"/media/output/{job_id}.png"}
    return {"status": "generating", "message": "generating"}


# from fastapi import FastAPI
# from fastapi.staticfiles import StaticFiles
# from celery.result import AsyncResult

# from app.celery_app import celery
# from app.tasks import generate_image_task

# app = FastAPI()

# # чтобы /static/out/*.png было доступно по HTTP
# app.mount("/static", StaticFiles(directory="/backend/static"), name="static")


# @app.post("/jobs")
# def create_job(prompt: str):
#     task = generate_image_task.delay(prompt)
#     return {"job_id": task.id}


# @app.get("/jobs/{job_id}/status")
# def job_status(job_id: str):
#     r = AsyncResult(job_id, app=celery)

#     # Celery states: PENDING, RECEIVED, STARTED, RETRY, SUCCESS, FAILURE + твои кастомные
#     if r.state in ("PENDING", "RECEIVED", "STARTED", "RETRY", "GENERATING"):
#         meta = r.info if isinstance(r.info, dict) else {}
#         return {"status": "generating", "message": meta.get("message", "generating")}

#     if r.state == "SUCCESS":
#         # то что вернула задача (dict)
#         result = r.result or {}
#         return {"status": "done", "image_url": result.get("image_url")}

#     if r.state == "FAILURE":
#         return {"status": "error", "error": str(r.info)}

#     return {"status": "generating"}
