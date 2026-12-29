"""Bootstrap do banco para o MVP: habilita PostGIS, cria as tabelas, garante
a organização/usuário de desenvolvimento usados como dono padrão de todo
registro anterior ao login (ver `app/auth.py`), fecha o acesso às tabelas
pela API automática da Supabase, copia o banco antigo quando pedido e
corrige a coluna `analysis_results.survey_id` para aceitar NULL (necessário
para os resultados de magnetic-rtp/anomaly-detection, que não são presos a
um levantamento — ver comentário em `models/analysis.py`).

`Base.metadata.create_all()` só cria tabelas que ainda não existem — não
altera colunas de uma tabela já criada em um deploy anterior. Por isso o
ALTER TABLE abaixo roda sempre, de forma idempotente (não dá erro se a
coluna já estiver nullable).

Uso: `python -m app.init_db`
Em produção (Fase 6), substituído por migrações versionadas com Alembic.
"""
from sqlalchemy import text

import app.models  # noqa: F401 — garante registro de todos os modelos
from app.config import get_settings
from app.database import Base, engine

# _DEV_ORG_ID é o ORG_ID de app/auth.py. _DEV_USER_ID é o dono dos levantamentos feitos antes do login:
# só quem está em ADMIN_USER_IDS vê esses (ou todos, com ACESSO_LEVANTAMENTOS=todos).
_DEV_ORG_ID = "00000000-0000-0000-0000-000000000001"
_DEV_USER_ID = "00000000-0000-0000-0000-000000000002"


def fechar_porta_lateral() -> None:
    """A Supabase oferece uma API pronta sobre o esquema `public`, chamada com a chave publicável, que é pública.
    Sem isto, uma tabela criada aqui poderia ser lida por fora desta API. Com RLS ligado e nenhuma política,
    ninguém passa por lá; esta API continua funcionando porque é a dona das tabelas. Fora da Supabase não muda nada."""
    with engine.begin() as conn:
        papeis = conn.execute(text("SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated')")).scalars().all()
        for tabela in Base.metadata.sorted_tables:
            conn.execute(text(f'ALTER TABLE "{tabela.name}" ENABLE ROW LEVEL SECURITY'))
            for papel in papeis:
                conn.execute(text(f'REVOKE ALL ON TABLE "{tabela.name}" FROM {papel}'))


def main() -> None:
    with engine.begin() as conn:
        # Na Supabase as extensões ficam num esquema próprio; no Render e no Docker, no padrão.
        tem_esquema = conn.execute(text("SELECT 1 FROM pg_namespace WHERE nspname = 'extensions'")).scalar()
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis" + (" WITH SCHEMA extensions" if tem_esquema else "")))

    Base.metadata.create_all(bind=engine)

    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE analysis_results ALTER COLUMN survey_id DROP NOT NULL"))

    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO organizations (id, name, plan) "
                "VALUES (:id, :name, :plan) "
                "ON CONFLICT (id) DO NOTHING"
            ),
            {"id": _DEV_ORG_ID, "name": "Organização de Desenvolvimento (MVP)", "plan": "trial"},
        )
        conn.execute(
            text(
                "INSERT INTO users (id, org_id, email, hashed_password, role) "
                "VALUES (:id, :org_id, :email, :hashed_password, :role) "
                "ON CONFLICT (id) DO NOTHING"
            ),
            {
                "id": _DEV_USER_ID,
                "org_id": _DEV_ORG_ID,
                "email": "dev@geophysics-ai.local",
                "hashed_password": "dev-placeholder-not-a-real-hash",
                "role": "analista",
            },
        )

    fechar_porta_lateral()

    if get_settings().database_url_antigo:
        from app.copiar_banco import copiar

        copiar(get_settings().database_url_antigo)

    print(
        "Banco inicializado: extensao PostGIS habilitada, tabelas criadas, "
        "organizacao/usuario de desenvolvimento garantidos, "
        "analysis_results.survey_id tornado nullable."
    )


if __name__ == "__main__":
    main()
