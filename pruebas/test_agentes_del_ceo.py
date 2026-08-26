"""Pruebas del reparto de trabajo entre varios workers de un mismo CEO.

`EjecutorDeAgente` sabe mapear ``(departamento, tipo_trabajo)`` a distintos
adaptadores desde la Fase 5, pero el CEO registraba uno solo: el que eligiera
el flag ``--agente``. Toda esa maquinaria quedaba sin usar.

Acá se cubre la traducción de los ``--agente`` a pares
``(clase, tipo_trabajo)``, que es lo que permite que un mismo departamento
tenga a Claude Code para lo pesado y al modelo directo para lo liviano.
"""

import pytest

from herramientas.ceo_departamental import (
    EspecificacionDeAgenteInvalida,
    analizar_agentes,
)


# ── El caso de siempre: un solo agente ────────────────────────────────────

def test_sin_agentes_declarados_queda_el_modelo_directo_de_comodin():
    """El CEO sin flags sigue arrancando: es el piso que nunca falta."""
    assert analizar_agentes(None) == [("modelo", "*")]


def test_lista_vacia_equivale_a_no_declarar_nada():
    assert analizar_agentes([]) == [("modelo", "*")]


def test_una_clase_sola_atiende_todo_el_departamento():
    assert analizar_agentes(["claude-code"]) == [("claude-code", "*")]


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


def test_dos_agentes_para_el_mismo_tipo_es_ambiguo_y_se_rechaza():
    """Si dos workers dicen atender «refactor», no hay forma de elegir."""
    with pytest.raises(EspecificacionDeAgenteInvalida) as error:
        analizar_agentes(["claude-code:refactor", "codex:refactor"])
    assert "refactor" in str(error.value)


def test_dos_comodines_tambien_son_ambiguos():
    with pytest.raises(EspecificacionDeAgenteInvalida):
        analizar_agentes(["modelo", "claude-code"])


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
