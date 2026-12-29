import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.auth import Usuario, levantamento_visivel, usuario_atual
from app.database import get_db

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.post("/generate")
def generate_report(
    survey_id: uuid.UUID,
    result_id: str | None = None,
    format: str = "pdf",
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
) -> JSONResponse:
    levantamento_visivel(db, usuario, survey_id)
    return JSONResponse(status_code=202, content={"survey_id": str(survey_id), "result_id": result_id, "format": format, "status": "queued"})


@router.get("/{survey_id}/download")
def download_report(survey_id: uuid.UUID, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    levantamento_visivel(db, usuario, survey_id)
    return JSONResponse(
        status_code=501,
        content={"detail": "Geração de PDF/DOCX do relatório técnico do levantamento geofísico entra na Fase 3 — endpoint e contrato já definidos."},
    )
