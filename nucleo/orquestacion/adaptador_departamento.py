"""Contrato de integración con un departamento federado.

Un `AdaptadorDeDepartamento` permite describir, consultar o accionar un
departamento mediante un contrato tipado. Traduce el protocolo particular del
módulo —HTTPS, MCP o cola—; nada más.

Frontera de autoridad (§17.2 del plan maestro): las reglas de identidad,
permisos, validación de esquema, auditoría y aprobación permanecen en
QuantumCore y en el CEO departamental. El adaptador no las reimplementa, no
las relaja y no deriva autoridad del contenido que transporta.

Por eso `accionar` recibe un registro de *control*: sólo un control
estructurado, autenticado y autorizado puede instruir una acción. El contenido
recuperado de repositorios, documentos o salidas de agentes viaja por separado
y siempre como dato no confiable.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AdaptadorDeDepartamento(Protocol):
    """Contrato operativo para describir, consultar o accionar un departamento."""

    def describir(self) -> dict[str, Any]:
        """Devuelve la identidad y las capacidades declaradas del departamento.

        Returns:
            Diccionario con al menos `departamento_id` y las capacidades que el
            módulo publica. No incluye secretos ni datos de dominio.
        """
        ...

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        """Lee un recurso del departamento sin modificar su estado.

        Args:
            recurso: nombre del recurso publicado en el contrato del módulo.
            parametros: filtros de la consulta.

        Returns:
            Respuesta del departamento tal como la devolvió, sin interpretar.
        """
        ...

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        """Solicita una acción al departamento.

        Args:
            accion: acción declarada en el contrato del módulo.
            control: registro de control ya validado por QuantumCore. Nunca es
                texto libre: el adaptador no convierte una cita en un comando.

        Returns:
            Acuse del departamento con el estado de la solicitud.
        """
        ...
