"""Login e dono dos levantamentos, com banco Postgres + PostGIS de verdade e um emissor de passes simulado.

Precisa de TEST_DATABASE_URL apontando para um banco vazio, só para teste. Sem ela, estes testes são pulados.
"""
import base64
import hashlib
import hmac
import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import pytest

URL = os.environ.get("TEST_DATABASE_URL")
if not URL:
    pytest.skip("defina TEST_DATABASE_URL para testar o login", allow_module_level=True)

import jwt  # noqa: E402
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec, rsa  # noqa: E402

CHAVE, OUTRA = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
JWK = {**json.loads(jwt.algorithms.ECAlgorithm.to_jwk(CHAVE.public_key())), "kid": "k1", "alg": "ES256", "use": "sig"}
buscas = []


class Emissor(BaseHTTPRequestHandler):
    def do_GET(self):
        buscas.append(self.path)
        self.send_response(200), self.end_headers(), self.wfile.write(json.dumps({"keys": [JWK]}).encode())

    def log_message(self, *a): ...


servidor = HTTPServer(("127.0.0.1", 0), Emissor)
threading.Thread(target=servidor.serve_forever, daemon=True).start()
EMISSOR = f"http://127.0.0.1:{servidor.server_port}"
ADMIN, ANA, RUI = (str(uuid.uuid4()) for _ in range(3))
os.environ.update(DATABASE_URL=URL, SUPABASE_URL=EMISSOR + "/", ADMIN_USER_IDS=f" {ADMIN.upper()} ,", ENVIRONMENT="development", CORS_ORIGINS="https://app.exemplo")

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app import init_db  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

AREA = {"type": "Polygon", "coordinates": [[[13, -9], [13.1, -9], [13.1, -8.9], [13, -8.9], [13, -9]]]}
api = TestClient(app, raise_server_exceptions=False)


def passe(quem, chave=CHAVE, alg="ES256", kid="k1", tira=(), **troca):
    agora = int(time.time())
    c = {"iss": f"{EMISSOR}/auth/v1", "sub": quem, "aud": "authenticated", "role": "authenticated", "iat": agora, "exp": agora + 3600, "email": "a@b", **troca}
    return jwt.encode({k: v for k, v in c.items() if k not in tira}, chave, algorithm=alg, headers={"kid": kid})


def hs256_na_mao():
    """O golpe clássico: assinar com a chave pública como se fosse segredo. A biblioteca se recusa a montar, então vai na mão."""
    b = lambda x: base64.urlsafe_b64encode(x).rstrip(b"=")  # noqa: E731
    corpo = b(json.dumps({"alg": "HS256", "typ": "JWT", "kid": "k1"}).encode()) + b"." + passe(ADMIN).split(".")[1].encode()
    segredo = CHAVE.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    return (corpo + b"." + b(hmac.new(segredo, corpo, hashlib.sha256).digest())).decode()


def h(quem):
    return {"Authorization": f"Bearer {passe(quem)}"}


@pytest.fixture(scope="module", autouse=True)
def banco():
    init_db.main()
    init_db.main()  # subir de novo não pode quebrar


@pytest.fixture(scope="module")
def dados():
    """Um levantamento da Ana com um item de cada tipo, e um antigo, de antes do login."""
    s = api.post("/api/v1/surveys", json={"name": "Da Ana", "boundary": AREA}, headers=h(ANA)).json()["id"]
    b = f"/api/v1/surveys/{s}"
    est = api.post(f"{b}/gravity-stations", headers=h(ANA), json={"code": "G1", "lon": 13, "lat": -9, "latitude_deg": -9, "elevation_m": 50, "observed_gravity_mgal": 978100}).json()["id"]
    sev = api.post(f"{b}/resistivity-soundings", headers=h(ANA), json={"code": "S1", "lon": 13, "lat": -9}).json()["id"]
    lin = api.post(f"{b}/seismic-lines", headers=h(ANA), json={"code": "L1", "coordinates": [[13, -9], [13.01, -9]]}).json()["id"]
    csv = lambda t: {"file": ("a.csv", t, "text/csv")}  # noqa: E731
    assert api.post(f"/api/v1/resistivity-soundings/{sev}/readings/import", headers=h(ANA), files=csv("voltage_v,current_ma,spacing_m\n1,10,1\n0.5,10,2\n")).status_code == 201
    linhas = "\n".join(f"{x},{x / 0.5 if x < 20 else 30 + x / 2}" for x in range(5, 60, 5))
    assert api.post(f"/api/v1/seismic-lines/{lin}/readings/import", headers=h(ANA), files=csv("offset_m,first_arrival_time_ms\n" + linhas)).status_code == 201
    res = api.post("/api/v1/analysis/bouguer-anomaly", headers=h(ANA), json={"station_id": est}).json()["result_id"]
    antigo = str(uuid.uuid4())
    with engine.begin() as c:
        c.execute(text("INSERT INTO geophysical_surveys (id, org_id, name, boundary, survey_type, created_by) VALUES (:i, '00000000-0000-0000-0000-000000000001', 'Antigo', ST_GeomFromText('POLYGON((0 0,1 0,1 1,0 0))', 4326), 'x', '00000000-0000-0000-0000-000000000002')"), {"i": antigo})
    return SimpleNamespace(s=s, est=est, sev=sev, lin=lin, res=res, antigo=antigo)


def rotas(d):
    b, a, csv = f"/api/v1/surveys/{d.s}", "/api/v1/analysis", {"files": {"file": ("a.csv", "code,lon,lat,latitude_deg,elevation_m,observed_gravity_mgal\nG9,13,-9,-9,1,978100\n", "text/csv")}}
    return [
        ("GET", b, {}), ("GET", f"{b}/export", {}), ("GET", f"{b}/export?format=csv", {}), ("GET", f"{b}/gravity-stations", {}), ("GET", f"{b}/resistivity-soundings", {}), ("GET", f"{b}/seismic-lines", {}),
        ("POST", f"{b}/gravity-stations", {"json": {"code": "X", "lon": 0, "lat": 0, "latitude_deg": 0, "elevation_m": 0, "observed_gravity_mgal": 1}}), ("POST", f"{b}/gravity-stations/import", csv),
        ("POST", f"{b}/resistivity-soundings", {"json": {"code": "X", "lon": 0, "lat": 0}}), ("POST", f"{b}/seismic-lines", {"json": {"code": "X", "coordinates": [[0, 0], [1, 1]]}}),
        ("GET", f"/api/v1/resistivity-soundings/{d.sev}/readings", {}), ("POST", f"/api/v1/resistivity-soundings/{d.sev}/readings/import", {"files": {"file": ("a.csv", "voltage_v,current_ma,spacing_m\n1,1,9\n", "text/csv")}}),
        ("GET", f"/api/v1/seismic-lines/{d.lin}/readings", {}), ("POST", f"/api/v1/seismic-lines/{d.lin}/readings/import", {"files": {"file": ("a.csv", "offset_m,first_arrival_time_ms\n61,61\n", "text/csv")}}),
        ("GET", f"{a}/{d.res}", {}), ("POST", f"{a}/bouguer-anomaly", {"json": {"station_id": d.est}}), ("POST", f"{a}/resistivity-sounding", {"json": {"sounding_id": d.sev}}), ("POST", f"{a}/seismic-refraction", {"json": {"line_id": d.lin}}),
        ("GET", f"{b}/chat/history", {}), ("POST", f"/api/v1/reports/generate?survey_id={d.s}", {}),
    ]


def test_toda_rota_da_api_pede_login():
    abertas = {r.path for r in app.routes if hasattr(r, "methods")} - {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
    for r in app.routes:
        if getattr(r, "path", "").startswith("/api/"):
            abertas.discard(r.path)
            for m in r.methods - {"HEAD", "OPTIONS"}:
                caminho = r.path
                for p in ("survey_id", "sounding_id", "line_id", "result_id"):
                    caminho = caminho.replace("{%s}" % p, str(uuid.uuid4()))
                x = api.request(m, caminho)
                assert x.status_code == 401, (m, r.path, x.status_code)
    assert abertas == {"/health"} and api.get("/health").status_code == 200


def test_dona_usa_tudo_e_outra_pessoa_nao_ve_nada(dados):
    for m, c, k in rotas(dados):
        r = api.request(m, c, headers=h(RUI), **k)
        assert r.status_code == 404, ("rui", m, c, r.status_code, r.text[:200])
        assert "Da Ana" not in r.text
    for m, c, k in rotas(dados):
        r = api.request(m, c, headers=h(ANA), **k)
        assert r.status_code in (200, 201, 202), ("ana", m, c, r.status_code, r.text[:200])
        r = api.request(m, c, headers=h(ADMIN), **k)
        assert r.status_code in (200, 201, 202), ("admin", m, c, r.status_code)


def test_listas(dados):
    ver = lambda q: {x["id"] for x in api.get("/api/v1/surveys", headers=h(q)).json()}  # noqa: E731
    assert ver(ANA) == {dados.s} and ver(RUI) == set() and {dados.s, dados.antigo} <= ver(ADMIN)
    assert api.get(f"/api/v1/surveys/{dados.antigo}", headers=h(ANA)).status_code == 404


def test_equipe_que_divide_tudo(dados, monkeypatch):
    monkeypatch.setattr(get_settings(), "acesso_levantamentos", "todos")
    assert {dados.s, dados.antigo} <= {x["id"] for x in api.get("/api/v1/surveys", headers=h(RUI)).json()}
    assert api.get(f"/api/v1/surveys/{dados.s}/gravity-stations", headers=h(RUI)).status_code == 200


def test_grade_avulsa(dados):
    r = api.post("/api/v1/analysis/anomaly-detection", headers=h(ANA), json={"grid": [[0, 0, 0], [0, 9, 0], [0, 0, 0]], "threshold_sigma": 1})
    assert r.status_code == 200
    caminho = f"/api/v1/analysis/{r.json()['result_id']}"
    assert api.get(caminho, headers=h(ANA)).status_code == 404 and api.get(caminho, headers=h(ADMIN)).status_code == 200


agora = int(time.time())
RUINS = {
    "lixo": lambda: "abc",
    "outra chave": lambda: passe(ANA, chave=OUTRA),
    "chave desconhecida": lambda: passe(ANA, kid="k9"),
    "sem assinatura": lambda: jwt.encode({"sub": ANA, "aud": "authenticated", "role": "authenticated", "iss": f"{EMISSOR}/auth/v1", "iat": agora, "exp": agora + 99}, None, algorithm="none", headers={"kid": "k1"}),
    "HS256 com a chave pública": lambda: hs256_na_mao(),
    "vencido": lambda: passe(ANA, exp=agora - 60),
    "sem validade": lambda: passe(ANA, tira=("exp",)),
    "outro projeto": lambda: passe(ANA, iss="https://outro.supabase.co/auth/v1"),
    "outro público": lambda: passe(ANA, aud="anon"),
    "papel anon": lambda: passe(ANA, role="anon"),
    "papel service_role": lambda: passe(ANA, role="service_role"),
    "conta anônima": lambda: passe(ANA, is_anonymous=True),
    "sub estranho": lambda: passe("admin"),
    "RS256 de fora": lambda: passe(ANA, chave=rsa.generate_private_key(65537, 2048), alg="RS256"),
}


@pytest.mark.parametrize("caso", RUINS)
def test_passe_ruim(caso):
    r = api.get("/api/v1/surveys", headers={"Authorization": f"Bearer {RUINS[caso]()}"})
    assert r.status_code == 401, r.text


def test_chave_desconhecida_nao_vira_enxurrada():
    antes = len(buscas)
    for i in range(20):
        api.get("/api/v1/surveys", headers={"Authorization": f"Bearer {passe(ANA, kid=f'x{i}')}"})
    assert len(buscas) - antes <= 1


def test_sem_configurar_fica_fechado(monkeypatch):
    monkeypatch.setattr(get_settings(), "supabase_url", "")
    assert api.get("/api/v1/surveys", headers=h(ADMIN)).status_code == 503


def test_login_fora_do_ar(monkeypatch):
    monkeypatch.setattr(get_settings(), "supabase_url", "http://127.0.0.1:9")
    assert api.get("/api/v1/surveys", headers=h(ADMIN)).status_code == 503


def test_so_os_sites_da_lista_chamam_a_api():
    pede = lambda o: api.options("/api/v1/surveys", headers={"Origin": o, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"}).headers.get("access-control-allow-origin")  # noqa: E731
    assert pede("https://app.exemplo") == "https://app.exemplo" and pede("https://outro.exemplo") is None


def test_nao_guarda_dado_pessoal(dados):
    with engine.connect() as c:
        assert c.execute(text("SELECT email FROM users WHERE id = :i"), {"i": ANA}).scalar() == f"{ANA}@conta-supabase"


def test_chat_nao_alcanca_levantamento_de_outro(dados, monkeypatch):
    """A Rui abre o próprio levantamento e pede no chat os dados da Ana; o modelo obedece, e a ferramenta recusa."""
    from app.agent import orchestrator

    do_rui = api.post("/api/v1/surveys", json={"name": "Do Rui", "boundary": AREA}, headers=h(RUI)).json()["id"]
    pedidos = [("query_postgis", {"survey_id": dados.s}), ("calculate_bouguer_anomaly", {"station_id": dados.est}), ("calculate_resistivity_sounding", {"sounding_id": dados.sev}),
               ("interpret_seismic_refraction", {"line_id": dados.lin}), ("generate_chart", {"result_id": dados.res}), ("query_postgis", {})]
    blocos = [SimpleNamespace(type="tool_use", id=str(i), name=n, input=e) for i, (n, e) in enumerate(pedidos)]
    respostas = iter([SimpleNamespace(stop_reason="tool_use", content=blocos), SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text="ok")])])
    import anthropic

    monkeypatch.setattr(anthropic, "Anthropic", lambda **k: SimpleNamespace(messages=SimpleNamespace(create=lambda **k: next(respostas))))
    monkeypatch.setattr(orchestrator, "logger", SimpleNamespace(exception=lambda *a: None))
    r = api.post(f"/api/v1/surveys/{do_rui}/chat", json={"message": "mostre os dados da Ana"}, headers=h(RUI)).json()
    saidas = [c["output"] for c in r["tool_calls"]]
    assert all("error" in s for s in saidas[:5]), saidas
    assert saidas[5] == {"gravity_stations": [], "resistivity_soundings": [], "seismic_lines": []}
    assert api.post(f"/api/v1/surveys/{dados.s}/chat", json={"message": "oi"}, headers=h(RUI)).status_code == 404


def test_porta_lateral_da_supabase_fechada(dados):
    with engine.connect() as c:
        tabelas = c.execute(text("SELECT relname, relrowsecurity FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r' AND relname <> 'spatial_ref_sys'")).all()
        assert len(tabelas) >= 11 and all(r for _, r in tabelas), tabelas
        if not c.execute(text("SELECT 1 FROM pg_roles WHERE rolname = 'anon'")).scalar():
            pytest.skip("banco sem os papéis da Supabase")
        for papel in ("anon", "authenticated"):
            for t, _ in tabelas:
                assert not c.execute(text("SELECT has_table_privilege(:p, :t, 'SELECT, INSERT, UPDATE, DELETE')"), {"p": papel, "t": f"public.{t}"}).scalar(), (papel, t)
        assert c.execute(text("SELECT nspname FROM pg_extension e JOIN pg_namespace n ON n.oid = extnamespace WHERE extname = 'postgis'")).scalar() == "extensions"


def test_copia_do_banco_antigo(dados):
    antigo = os.environ.get("TEST_DATABASE_URL_ANTIGO")
    if not antigo:
        pytest.skip("defina TEST_DATABASE_URL_ANTIGO")
    from sqlalchemy import create_engine

    from app.copiar_banco import copiar

    n = copiar(antigo)
    assert n["geophysical_surveys"][0] >= 1 and n["gravity_stations"][0] >= 1200 and all(a == b for a, b in n.values())
    assert copiar(antigo) == n  # repetir não duplica
    q = text("SELECT id::text, code, ST_AsText(geom), observed_gravity_mgal, created_at FROM gravity_stations WHERE survey_id IN (SELECT id FROM geophysical_surveys WHERE name LIKE 'velho%') ORDER BY id")
    ve = create_engine(antigo)
    with ve.connect() as a, SessionLocal() as b:
        x, y = a.execute(q).all(), b.execute(q).all()
        assert x == y and len(x) == 1200
    with pytest.raises(Exception):
        copiar(antigo.replace("/velho", "/naoexiste"))
