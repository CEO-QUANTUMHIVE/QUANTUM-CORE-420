"""Contrato mínimo del reflejo GitHub -> QuantumCore -> Memoria."""

from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
MIGRACION = (
    RAIZ / "supabase/migrations/20260821010000_github_a_memoria.sql"
).read_text(encoding="utf-8")
RUTA = (RAIZ / "interfaz/app/v1/github/webhook/route.ts").read_text(
    encoding="utf-8"
)


def test_webhook_resuelve_repositorio_desde_el_cuerpo_firmado():
    assert "identificarRepositorioGitHub(carga)" in RUTA
    assert 'peticion.headers.get("x-quantum-repositorio")' not in RUTA
    assert "autenticar(peticion)" not in RUTA
    assert '"github_webhook_de_app"' in RUTA


def test_migracion_deduplica_antes_de_escribir_memoria():
    assert "v_evento_id := quantumcore.github_registrar_webhook" in MIGRACION
    assert "if v_evento_id is null then" in MIGRACION
    assert "'duplicado', true" in MIGRACION


def test_push_registra_commits_y_un_resumen_no_confiable():
    assert "p_tipo_evento = 'push'" in MIGRACION
    assert "quantumcore.github_registrar_commit" in MIGRACION
    assert "insert into quantumcore.resumenes_departamento" in MIGRACION
    assert "'interno_departamento', 'promovido', true" in MIGRACION
    assert "p_carga->'commits'" in MIGRACION


def test_pull_request_se_refleja_sin_copiar_archivos():
    assert "p_tipo_evento = 'pull_request'" in MIGRACION
    assert "github_pull_request" in MIGRACION
    assert "diff" not in MIGRACION.lower()


def test_rpc_solo_es_ejecutable_por_service_role():
    assert "from public, anon, authenticated" in MIGRACION
    assert "to service_role" in MIGRACION
    bloque_interno = MIGRACION.split(
        "create or replace function api_quantumcore.github_webhook_de_app", 1
    )[0]
    assert "security definer" in bloque_interno
    assert "repositorio_no_autorizado" in bloque_interno
