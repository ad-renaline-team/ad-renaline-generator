from uuid import uuid4
import asyncio

from fastapi import APIRouter

from app.schemas.job import Job

router = APIRouter(prefix="/jobs")


@router.post("/create")
async def create_job(job: Job):
    return {"job_id": uuid4(), "status": "queued"}


@router.get("/{job_id}")
async def get_job(job_id: int):
    return {"job_id": uuid4(), "status": "image_generating"}


@router.delete("/{job_id}/cancel")
async def cancel_job(job_id: int):
    return {"job_id": uuid4(), "status": "canceled"}