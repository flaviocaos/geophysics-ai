"""Ponto de entrada da API do Geophysics AI."""
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import usuario_atual
from app.config import get_settings
from app.routers import analysis, chat, field_readings, reports, surveys

settings = get_settings()

app = FastAPI(
    title="Geophysics AI",
    description="Redução e interpretação de dados brutos de levantamento geofísico de campo — gravimetria (anomalia Bouguer), magnetometria (redução ao polo), eletrorresistividade (SEV) e sísmica de refração",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origens or (["*"] if settings.environment == "development" else []),
    allow_methods=["*"],
    allow_headers=["*"],
)

# O login vale para todas as rotas daqui, inclusive as que forem criadas depois. Só /health fica aberta.
for r in (surveys, field_readings, analysis, chat, reports):
    app.include_router(r.router, dependencies=[Depends(usuario_atual)])


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "geophysics-ai-backend", "environment": settings.environment}
