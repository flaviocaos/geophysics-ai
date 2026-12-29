"""Login do Geophysics AI: confere o passe da Supabase e decide quem vê cada levantamento.

Quem guarda e confere a senha é a Supabase. Aqui chega só o passe (JWT) no cabeçalho Authorization, e a API
confere a assinatura com a chave PÚBLICA do projeto. Nenhuma chave secreta da Supabase é usada neste servidor.

Regra: sem passe válido, 401. Levantamento de outra pessoa responde 404, igual ao que não existe.
Sem as variáveis do login configuradas, a API recusa tudo (503) em vez de abrir.
"""
import logging
import time
import uuid
from dataclasses import dataclass
from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    AnalysisResult,
    GeophysicalSurvey,
    GravityStation,
    ResistivitySounding,
    SeismicLine,
    User,
)

logger = logging.getLogger(__name__)

ORG_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
_passe = HTTPBearer(auto_error=False, description="Passe da Supabase, recebido no login")


@dataclass(frozen=True)
class Usuario:
    id: uuid.UUID
    admin: bool = False


class _Chaves(jwt.PyJWKClient):
    """Chaves públicas guardadas por 10 minutos. Passe com chave desconhecida só provoca nova busca a cada 30 s."""

    _ultima_busca = float("-inf")

    def fetch_data(self):
        self._ultima_busca = time.monotonic()
        return super().fetch_data()

    def get_signing_keys(self, refresh: bool = False):
        if refresh and time.monotonic() - self._ultima_busca < 30:
            refresh = False
        return super().get_signing_keys(refresh)


@lru_cache
def _chaves(endereco: str) -> _Chaves:
    return _Chaves(f"{endereco}/auth/v1/.well-known/jwks.json", lifespan=600, timeout=10)


def usuario_atual(credencial: HTTPAuthorizationCredentials | None = Depends(_passe)) -> Usuario:
    settings = get_settings()
    endereco = settings.supabase_url.strip().rstrip("/")
    if not endereco:
        raise HTTPException(status_code=503, detail="Login não configurado no servidor")
    recusa = HTTPException(status_code=401, detail="Entre com o seu e-mail e senha", headers={"WWW-Authenticate": "Bearer"})
    if credencial is None:
        raise recusa
    try:
        chave = _chaves(endereco).get_signing_key_from_jwt(credencial.credentials)
        dados = jwt.decode(
            credencial.credentials,
            chave.key,
            algorithms=[chave.algorithm_name] if chave.algorithm_name in ("ES256", "RS256") else [],  # quem manda é a chave, não o passe
            audience="authenticated",
            issuer=f"{endereco}/auth/v1",
            leeway=30,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
        if dados.get("role") != "authenticated" or dados.get("is_anonymous"):
            raise recusa
        quem = uuid.UUID(dados["sub"])
    except jwt.PyJWKClientConnectionError as exc:
        logger.error("Não consegui buscar as chaves públicas do login: %s", exc)
        raise HTTPException(status_code=503, detail="O serviço de login não respondeu") from exc
    except (jwt.PyJWTError, ValueError) as exc:
        raise recusa from exc
    return Usuario(id=quem, admin=str(quem) in settings.admins)


def garantir_usuario(db: Session, usuario: Usuario) -> None:
    """Cria a linha local que `created_by` exige. Guarda só o número da conta: e-mail e senha ficam na Supabase."""
    from sqlalchemy.dialects.postgresql import insert

    db.execute(
        insert(User)
        .values(id=usuario.id, org_id=ORG_ID, email=f"{usuario.id}@conta-supabase", hashed_password="na-supabase", role="analista")
        .on_conflict_do_nothing(index_elements=["id"])
    )


def ve_tudo(usuario: Usuario) -> bool:
    return usuario.admin or get_settings().acesso_levantamentos == "todos"


def levantamento_visivel(db: Session, usuario: Usuario, survey_id: uuid.UUID) -> GeophysicalSurvey:
    survey = db.get(GeophysicalSurvey, survey_id)
    if survey is None or not (ve_tudo(usuario) or survey.created_by == usuario.id):
        raise HTTPException(status_code=404, detail="Levantamento não encontrado")
    return survey


_NAO_ACHEI = {
    GravityStation: "Estação não encontrada",
    ResistivitySounding: "Sondagem não encontrada",
    SeismicLine: "Linha sísmica não encontrada",
    AnalysisResult: "Resultado de análise não encontrado",
}


def item_visivel(db: Session, usuario: Usuario, modelo, item_id: uuid.UUID | str):
    """Estação, sondagem, linha ou resultado, se o levantamento a que pertence puder ser visto por esta pessoa."""
    nao_achei = HTTPException(status_code=404, detail=_NAO_ACHEI[modelo])
    try:
        item = db.get(modelo, item_id if isinstance(item_id, uuid.UUID) else uuid.UUID(item_id))
    except ValueError as exc:
        raise nao_achei from exc
    if item is None:
        raise nao_achei
    if item.survey_id is None:  # análise de grade avulsa: não guarda dono
        if ve_tudo(usuario):
            return item
        raise nao_achei
    try:
        levantamento_visivel(db, usuario, item.survey_id)
    except HTTPException as exc:
        raise nao_achei from exc
    return item


_CAMPOS_DO_CHAT = {"station_id": GravityStation, "sounding_id": ResistivitySounding, "line_id": SeismicLine, "result_id": AnalysisResult}


def conferir_ferramenta(db: Session, survey_id: uuid.UUID, entrada: dict) -> str | None:
    """O chat só mexe no levantamento aberto, mesmo que a mensagem peça outro. Devolve o motivo da recusa, ou None."""
    if "survey_id" in entrada and str(entrada["survey_id"]).lower() != str(survey_id):
        return "o chat só acessa o levantamento aberto"
    for campo, modelo in _CAMPOS_DO_CHAT.items():
        if entrada.get(campo) is None:
            continue
        try:
            item = db.get(modelo, uuid.UUID(str(entrada[campo])))
        except ValueError:
            item = None
        if item is None or item.survey_id != survey_id:
            return f"{campo} não pertence ao levantamento aberto"
    return None
