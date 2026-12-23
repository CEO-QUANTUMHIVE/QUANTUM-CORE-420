"""Contrato de la vinculación de varios repositorios a un departamento."""

import re
from pathlib import Path

import pytest

from herramientas.vincular_repositorio import validar_argumentos

RAIZ = Path(__file__).resolve().parents[1]
MIGRACION = (
    RAIZ / "supabase/migrations/20261223010000_repositorios_por_componente.sql"
).read_text(encoding="utf-8")
RETROCESO = (
    RAIZ / "supabase/retrocesos/20261223010000_repositorios_por_componente_down.sql"
).read_text(encoding="utf-8")
FIRMA = "vincular_repositorio_a_departamento(text,text,text,text,text,bigint,text)"


def _cuerpo_vincular() -> str:
    inicio = MIGRACION.index("create or replace function quantumcore.vincular_repositorio_a_departamento")
    fin = MIGRACION.index("create or replace function api_quantumcore.vincular_repositorio_a_departamento")
    return MIGRACION[inicio:fin]


def test_no_crea_departamentos_ni_toca_su_ceo():
    cuerpo = _cuerpo_vincular()
    assert "insert into quantumcore.departamentos" not in cuerpo
    assert "update quantumcore.departamentos" not in cuerpo
    assert "quantumcore.agentes" not in cuerpo
    assert "quantumcore.ceos" not in cuerpo
    assert "departamento_desconocido" in cuerpo


def test_no_reasigna_un_repositorio_de_otro_departamento():
    cuerpo = _cuerpo_vincular()
    assert "repositorio_de_otro_departamento" in cuerpo
    # El update sólo corre sobre un repositorio que ya es del departamento.
    actualizacion = cuerpo.split("update quantumcore.repositorios", 1)[1].split("where", 1)[0]
    assert "departamento_id" not in actualizacion


def test_la_conexion_principal_queda_reservada():
    cuerpo = _cuerpo_vincular()
    assert "p_componente = 'repositorio'" in cuerpo
    assert "componente_en_uso" in cuerpo


def test_solo_service_role_ejecuta_y_hay_puente_publico():
    for esquema in ("quantumcore", "api_quantumcore", "public"):
        assert f"revoke all on function {esquema}.{FIRMA}" in MIGRACION
        assert re.search(
            rf"grant execute on function {esquema}\.{re.escape(FIRMA)}\s+to service_role",
            MIGRACION,
        )


def test_el_contexto_conserva_repositorio_y_agrega_repositorios():
    assert "'repositorio', (" in MIGRACION
    assert "'repositorios', coalesce((" in MIGRACION


def test_el_retroceso_quita_la_funcion_y_restaura_el_contexto():
    for esquema in ("public", "api_quantumcore", "quantumcore"):
        assert f"drop function if exists {esquema}.{FIRMA}" in RETROCESO
    assert "create or replace function quantumcore.contexto_de_departamento" in RETROCESO
    assert "'repositorios'" not in RETROCESO


@pytest.mark.parametrize(
    "argumentos",
    [
        ("Biblioteca", "app-pwa", "A/B", "quantumcore/"),
        ("biblioteca-inteligente", "repositorio", "A/B", "quantumcore/"),
        ("biblioteca-inteligente", "app-pwa", "sin-barra", "quantumcore/"),
        ("biblioteca-inteligente", "app-pwa", "A/B", "sin-barra-final"),
    ],
)
def test_la_herramienta_rechaza_lo_que_rechazaria_la_base(argumentos):
    with pytest.raises(SystemExit):
        validar_argumentos(*argumentos)


def test_la_herramienta_acepta_la_app_de_la_biblioteca():
    validar_argumentos(
        "biblioteca-inteligente", "app-pwa", "CEO-QUANTUMHIVE/app-biblioteca-inteligente-", "quantumcore/"
    )
