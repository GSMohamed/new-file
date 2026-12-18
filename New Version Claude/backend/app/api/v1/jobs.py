"""Async job endpoints for large datasets (submit + poll)."""
from celery.result import AsyncResult
from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.core.rbac import require_feature
from app.schemas.auth import CurrentUser
from app.workers.celery_app import celery_app
from app.workers.tasks import clean_dataset_task

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/clean")
async def submit_clean(
    file: UploadFile = File(...),
    iterative_imputation: bool = Form(False),
    outlier_removal: bool = Form(False),
    harmonization: bool = Form(False),
    user: CurrentUser = Depends(require_feature("edit_mode")),
):
    raw = await file.read()
    task = clean_dataset_task.delay(
        raw, file.filename or "data.csv",
        {"iterative_imputation": iterative_imputation, "outlier_removal": outlier_removal,
         "harmonization": harmonization},
        user.role,
    )
    return {"job_id": task.id, "status": "queued"}


@router.get("/{job_id}")
def job_status(job_id: str):
    res = AsyncResult(job_id, app=celery_app)
    payload = {"job_id": job_id, "status": res.status.lower()}
    if res.successful():
        payload["result"] = res.result
    elif res.failed():
        payload["error"] = "Job failed. Check worker logs."
    return payload