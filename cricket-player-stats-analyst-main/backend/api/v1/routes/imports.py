import json
from io import BytesIO

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.cricket.import_service import import_player_records
from backend.cricket.importers import parse_csv_text, parse_json_text
from backend.cricket.intelligence_models import DataVerificationStatus, ImportBatch
from backend.cricket.sources.cricsheet import ALLOWED_ARCHIVES, CricsheetSource
from backend.cricket.schemas import ImportStatusRead

router = APIRouter(prefix="/imports", tags=["imports"])


class ImportRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    source_name: str = Field(min_length=1, max_length=200)
    source_url: str | None = Field(default=None, max_length=1000)
    file_format: str
    data_status: DataVerificationStatus = DataVerificationStatus.UNVERIFIED
    text: str = Field(max_length=10_000_000)

    @field_validator("name", "source_name")
    @classmethod
    def require_nonblank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value must not be blank")
        return value


@router.post("/players")
def import_players(payload: ImportRequest, db: Session = Depends(get_db)):
    file_format = payload.file_format.lower()
    try:
        if file_format == "csv":
            records = parse_csv_text(payload.text)
        elif file_format == "json":
            records = parse_json_text(payload.text)
        else:
            raise HTTPException(status_code=400, detail="file_format must be csv or json")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc.msg}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    batch = import_player_records(
        db,
        records,
        name=payload.name,
        source_name=payload.source_name,
        source_url=payload.source_url,
        file_format=file_format,
        data_status=payload.data_status,
    )
    return {
        "id": batch.id,
        "status": batch.status.value,
        "rows_total": batch.rows_total,
        "rows_accepted": batch.rows_accepted,
        "rows_rejected": batch.rows_rejected,
        "duplicate_rows": batch.duplicate_rows,
        "summary": batch.summary,
    }


@router.get("/history")
def import_history(limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    batches = db.query(ImportBatch).order_by(ImportBatch.started_at.desc()).limit(limit).all()
    return [
        {
            "id": batch.id,
            "name": batch.name,
            "source_name": batch.source_name,
            "source_url": batch.source_url,
            "file_format": batch.file_format,
            "status": batch.status.value,
            "data_status": batch.data_status.value,
            "rows_total": batch.rows_total,
            "rows_accepted": batch.rows_accepted,
            "rows_rejected": batch.rows_rejected,
            "duplicate_rows": batch.duplicate_rows,
            "retry_count": batch.retry_count,
            "last_error": batch.last_error,
            "freshness_at": batch.freshness_at,
            "started_at": batch.started_at,
            "completed_at": batch.completed_at,
            "summary": batch.summary,
        }
        for batch in batches
    ]


@router.get("/{batch_id}", response_model=ImportStatusRead)
def import_status(batch_id: int, db: Session = Depends(get_db)):
    batch = db.get(ImportBatch, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Import batch not found")
    return {
        "id": batch.id,
        "name": batch.name,
        "source_name": batch.source_name,
        "status": batch.status.value,
        "data_status": batch.data_status.value,
        "rows_total": batch.rows_total,
        "rows_accepted": batch.rows_accepted,
        "rows_rejected": batch.rows_rejected,
        "duplicate_rows": batch.duplicate_rows,
        "retry_count": batch.retry_count,
        "last_error": batch.last_error,
        "freshness_at": batch.freshness_at,
        "completed_at": batch.completed_at,
        "summary": batch.summary,
        "errors": [
            {
                "id": error.id,
                "row_number": error.row_number,
                "entity_type": error.entity_type,
                "code": error.code,
                "message": error.message,
            }
            for error in batch.errors
        ],
    }


@router.post("/cricsheet/upload")
async def upload_cricsheet_archive(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Upload a Cricsheet .zip archive")
    content = await file.read(512 * 1024 * 1024 + 1)
    if len(content) > 512 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Cricsheet ZIP archive exceeds 512 MiB")
    try:
        batch = CricsheetSource().ingest(
            db,
            BytesIO(content),
            filename=file.filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1][:200],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "id": batch.id,
        "status": batch.status.value,
        "rows_total": batch.rows_total,
        "rows_accepted": batch.rows_accepted,
        "rows_rejected": batch.rows_rejected,
        "duplicate_rows": batch.duplicate_rows,
        "summary": batch.summary,
    }


@router.post("/cricsheet/download")
def download_cricsheet_archive(
    archive: str = Query("recently_added_7_json"),
    db: Session = Depends(get_db),
):
    if archive not in ALLOWED_ARCHIVES:
        raise HTTPException(status_code=400, detail="Unsupported Cricsheet archive")
    source = CricsheetSource()
    try:
        content = source.fetch_archive(archive)
        batch = source.ingest(db, BytesIO(content), filename=f"{archive}.zip")
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "id": batch.id,
        "status": batch.status.value,
        "rows_total": batch.rows_total,
        "rows_accepted": batch.rows_accepted,
        "rows_rejected": batch.rows_rejected,
        "duplicate_rows": batch.duplicate_rows,
        "summary": batch.summary,
    }
