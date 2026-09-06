"""Pruebas del reparto de trabajo entre varios workers de un mismo CEO.

`EjecutorDeAgente` sabe mapear ``(departamento, tipo_trabajo)`` a distintos
adaptadores desde la Fase 5, pero el CEO registraba uno solo: el que eligiera
el flag ``--agente``. Toda esa maquinaria quedaba sin usar.

Acá se cubre la traducción de los ``--agente`` a pares
``(clase, tipo_trabajo)``, que es lo que permite que un mismo departamento
tenga a Claude Code para lo pesado y al modelo directo para lo liviano.
"""

import os

import pytest

import herramientas.ceo_departamental as modulo_ceo

from herramientas.ceo_departamental import (
    ClienteDeControlPostgres,
    EspecificacionDeAgenteInvalida,
    analizar_agentes,
    preparar_entorno_opencode,
)


# ── El caso de siempre: un solo agente ────────────────────────────────────

def test_sin_agentes_declarados_queda_el_modelo_directo_de_comodin():
    """El CEO sin flags sigue arrancando: es el piso que nunca falta."""
    assert analizar_agentes(None) == [("modelo", "*")]


def test_lista_vacia_equivale_a_no_declarar_nada():
    assert analizar_agentes([]) == [("modelo", "*")]


def test_una_clase_sola_atiende_todo_el_departamento():
    assert analizar_agentes(["claude-code"]) == [("claude-code", "*")]


def test_opencode_azure_carga_solo_su_credencial(monkeypatch):
    monkeypatch.delenv("AZURE_VPS_API_KEY", raising=False)
    monkeypatch.delenv("OTRO_SECRETO", raising=False)
    monkeypatch.setattr(
        modulo_ceo,
        "leer_variables_del_entorno",
        lambda: {"AZURE_VPS_API_KEY": "clave-de-prueba", "OTRO_SECRETO": "no-copiar"},
    )

    preparar_entorno_opencode("azure-vps/gpt-5-mini-codigo")

    assert os.environ["AZURE_VPS_API_KEY"] == "clave-de-prueba"
    assert "OTRO_SECRETO" not in os.environ


def test_opencode_no_carga_secretos_para_otro_proveedor(monkeypatch):
    monkeypatch.delenv("AZURE_VPS_API_KEY", raising=False)
    consultar = lambda: pytest.fail("no debía leer .env.local")
    monkeypatch.setattr(modulo_ceo, "leer_variables_del_entorno", consultar)

    preparar_entorno_opencode("opencode/mimo-v2.5-free")

    assert "AZURE_VPS_API_KEY" not in os.environ


# ── El reparto por tipo de trabajo ────────────────────────────────────────

def test_la_clase_con_dos_puntos_declara_el_tipo_que_atiende():
    assert analizar_agentes(["claude-code:refactor"]) == [("claude-code", "refactor")]


def test_varios_agentes_reparten_el_departamento_por_tipo():
    especificaciones = ["modelo", "claude-code:refactor", "codex:pruebas"]
    assert analizar_agentes(especificaciones) == [
        ("modelo", "*"),
        ("claude-code", "refactor"),
        ("codex", "pruebas"),
    ]


def test_el_orden_declarado_se_conserva():
    """El registro es por clave, pero el orden importa para lo que se imprime."""
    assert analizar_agentes(["codex:pruebas", "modelo"]) == [
        ("codex", "pruebas"),
        ("modelo", "*"),
    ]


def test_el_harness_es_una_clase_valida():
    """DeepSeek Harness ejecuta comandos pero paga con clave de API."""
    assert analizar_agentes(["harness:pesado"]) == [("harness", "pesado")]


def test_el_reparto_por_peso_que_ahorra_creditos():
    """Lo liviano al modelo directo, lo que ejecuta comandos al harness."""
    assert analizar_agentes(["modelo", "harness:pesado", "harness:pruebas"]) == [
        ("modelo", "*"),
        ("harness", "pesado"),
        ("harness", "pruebas"),
    ]


def test_una_misma_clase_puede_atender_dos_tipos():
    assert analizar_agentes(["modelo:documentar", "modelo:configuracion"]) == [
        ("modelo", "documentar"),
        ("modelo", "configuracion"),
    ]


# ── Lo que se rechaza, y por qué ──────────────────────────────────────────

def test_una_clase_desconocida_se_rechaza_nombrando_las_validas():
    with pytest.raises(EspecificacionDeAgenteInvalida) as error:
        analizar_agentes(["kimi"])
    assert "kimi" in str(error.value)


def test_dos_clases_para_el_mismo_tipo_forman_una_cadena_de_respaldo():
    """Dos workers distintos para «refactor» ya no son ambiguos: son cadena.

    El orden es la preferencia: primero Codex —suscripción, gratis al margen—,
    y si se queda sin cuota, cae a OpenCode.
    """
    assert analizar_agentes(["codex:refactor", "opencode:refactor"]) == [
        ("codex", "refactor"),
        ("opencode", "refactor"),
    ]


def test_dos_comodines_forman_una_cadena_para_todo_el_departamento():
    assert analizar_agentes(["codex", "opencode"]) == [
        ("codex", "*"),
        ("opencode", "*"),
    ]


def test_la_misma_clase_repetida_para_un_tipo_se_rechaza():
    """Repetir la misma clase no agrega respaldo: es el mismo agente otra vez."""
    with pytest.raises(EspecificacionDeAgenteInvalida) as error:
        analizar_agentes(["codex:liviano", "codex:liviano"])
    assert "dos veces" in str(error.value)


def test_la_misma_clase_repetida_de_comodin_se_rechaza():
    with pytest.raises(EspecificacionDeAgenteInvalida):
        analizar_agentes(["modelo", "modelo"])


def test_el_tipo_vacio_despues_de_los_dos_puntos_se_rechaza():
    with pytest.raises(EspecificacionDeAgenteInvalida):
        analizar_agentes(["modelo:"])


def test_la_clase_vacia_antes_de_los_dos_puntos_se_rechaza():
    with pytest.raises(EspecificacionDeAgenteInvalida):
        analizar_agentes([":refactor"])


def test_se_limpian_los_espacios_alrededor():
    assert analizar_agentes([" claude-code : refactor "]) == [
        ("claude-code", "refactor")
    ]


class _CursorDeReclamo:
    def __init__(self):
        self.llamadas = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, consulta, parametros):
        self.llamadas.append((consulta, parametros))

    def fetchone(self):
        return (None,)


class _ConexionDeReclamo:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self):
        return self._cursor

    def commit(self):
        pass


def test_el_cliente_filtra_el_reclamo_por_los_carriles_atendidos(monkeypatch):
    cursor = _CursorDeReclamo()
    monkeypatch.setattr(
        "psycopg.connect", lambda **_: _ConexionDeReclamo(cursor)
    )
    cliente = ClienteDeControlPostgres(
        {}, "dept-1", "repo-1", "agente-1", frozenset({"pruebas", "liviano"})
    )
    assert cliente.reclamar() is None
    consulta, parametros = cursor.llamadas[0]
    assert "%s::text[]" in consulta
    assert parametros[-1] == ["liviano", "pruebas"]


def test_un_worker_comodin_no_restringe_el_reclamo(monkeypatch):
    cursor = _CursorDeReclamo()
    monkeypatch.setattr(
        "psycopg.connect", lambda **_: _ConexionDeReclamo(cursor)
    )
    cliente = ClienteDeControlPostgres(
        {}, "dept-1", "repo-1", "agente-1", frozenset({"*", "pruebas"})
    )
    assert cliente.reclamar() is None
    assert cursor.llamadas[0][1][-1] is None
