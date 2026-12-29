"""Copia os dados do banco antigo para o atual, linha por linha. Só lê o antigo e nunca apaga nada.

Roda sozinho quando o servidor sobe com DATABASE_URL_ANTIGO definida (ver init_db.py). Pode repetir: linha que já
existe fica como está. Se algo falhar ou a contagem não bater, o servidor não sobe e o Render mantém a versão anterior.
"""
from sqlalchemy import create_engine, func, select
from sqlalchemy.dialects.postgresql import insert

import app.models  # noqa: F401
from app.database import Base, engine

LOTE = 500


def copiar(url_antigo: str) -> dict[str, tuple[int, int]]:
    antigo = create_engine(url_antigo.replace("postgres://", "postgresql://", 1), execution_options={"postgresql_readonly": True})
    contagem: dict[str, tuple[int, int]] = {}
    try:
        with antigo.connect() as origem, engine.begin() as destino:
            for tabela in Base.metadata.sorted_tables:  # ordem que respeita as ligações entre tabelas
                chave = list(tabela.primary_key.columns)
                linhas = origem.execution_options(stream_results=True).execute(select(tabela).order_by(*chave)).mappings()
                lidas, ids = 0, []
                while bloco := linhas.fetchmany(LOTE):
                    destino.execute(insert(tabela).on_conflict_do_nothing(), [dict(x) for x in bloco])
                    lidas += len(bloco)
                    ids += [x["id"] for x in bloco]
                la = sum(
                    destino.execute(select(func.count()).select_from(tabela).where(tabela.c.id.in_(ids[i : i + LOTE]))).scalar_one()
                    for i in range(0, len(ids), LOTE)
                )
                contagem[tabela.name] = (lidas, la)
                if la != lidas:
                    raise RuntimeError(f"cópia incompleta em {tabela.name}: {la} de {lidas} linhas")
    finally:
        antigo.dispose()
    print("Banco antigo copiado: " + ", ".join(f"{t} {n}" for t, (n, _) in contagem.items() if n))
    return contagem
