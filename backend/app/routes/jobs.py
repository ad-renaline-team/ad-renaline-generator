from fastapi import APIRouter, Header, Query

from app.schemas.job import Job
from app.services.pipeline.jobs_service import (
    create_job as create_job_service,
)
from app.services.pipeline.jobs_service import (
    get_job_image_download,
    get_job_status,
)

router = APIRouter(prefix="/jobs")


@router.post("/create")
async def create_job(
    job: Job,
    uid: str = Header(..., description="session uid"),
    retry: bool = False,
    stories_mode: bool = Query(False),
):
    return await create_job_service(
        job=job, uid=uid, retry=retry, stories_mode=stories_mode
    )


@router.get("/jobs/{job_id}/status")
def job_status(job_id: str):
    return get_job_status(job_id)


@router.get("/jobs/{job_id}/download")
def job_image_download(job_id: str, image_index: int = Query(0, ge=0)):
    return get_job_image_download(job_id=job_id, image_index=image_index)
