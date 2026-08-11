"""Pruebas del protocolo AdaptadorDeDepartamento.

El adaptador traduce el protocolo particular de un departamento. Las reglas de
identidad, permisos, auditoría y aprobación viven en QuantumCore y en el CEO
departamental; el adaptador sólo transporta.

`AdaptadorFalso` se reutiliza en las pruebas del registro y de la delegación.
"""

from typing import Any

import pytest

from nucleo.orquestacion.adaptador_departamento import AdaptadorDeDepartamento


class AdaptadorFalso:
    """Implementación mínima del protocolo, con registro de llamadas."""

    def __init__(self, departamento_id: str = "departamento-falso") -> None:
        self.departamento_id = departamento_id
        self.llamadas: list[tuple[str, dict[str, Any]]] = []

    def describir(self) -> dict[str, Any]:
        self.llamadas.append(("describir", {}))
        return {
            "departamento_id": self.departamento_id,
            "capacidades": ["construir_pagina", "ejecutar_pruebas"],
            "version_contrato": "1.0",
        }

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        self.llamadas.append(("consultar", {"recurso": recurso, "parametros": parametros}))
        return {"recurso": recurso, "estado": "en_ejecucion"}

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        self.llamadas.append(("accionar", {"accion": accion, "control": control}))
        return {"accion": accion, "estado": "aceptada"}


class AdaptadorIncompleto:
    """Le falta `accionar`: no debe cumplir el protocolo."""

    def describir(self) -> dict[str, Any]:
        return {}

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        return {}


def test_el_falso_cumple_el_protocolo():
    assert isinstance(AdaptadorFalso(), AdaptadorDeDepartamento)


def test_un_adaptador_sin_accionar_no_cumple_el_protocolo():
    assert not isinstance(AdaptadorIncompleto(), AdaptadorDeDepartamento)


def test_describir_declara_departamento_y_capacidades():
    adaptador = AdaptadorFalso("departamento-web")
    descripcion = adaptador.describir()
    assert descripcion["departamento_id"] == "departamento-web"
    assert "capacidades" in descripcion


def test_consultar_no_modifica_estado():
    adaptador = AdaptadorFalso()
    adaptador.consultar("trabajo", {"trabajo_id": "t1"})
    assert [nombre for nombre, _ in adaptador.llamadas] == ["consultar"]


def test_accionar_recibe_un_registro_de_control_estructurado():
    adaptador = AdaptadorFalso()
    control = {"departamento_id": "departamento-web", "permisos": ("leer", "escribir")}
    adaptador.accionar("construir_pagina", control)
    _, datos = adaptador.llamadas[-1]
    assert datos["accion"] == "construir_pagina"
    assert isinstance(datos["control"], dict)
    assert not isinstance(datos["control"], str)


def test_el_protocolo_no_se_puede_instanciar():
    with pytest.raises(TypeError):
        AdaptadorDeDepartamento()  # type: ignore[abstract]
