"""Bucle unitario de NodoQuantum.

La conexión siempre sale desde el nodo. Este módulo no expone terminal remota y
no interpreta texto como comando.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from .perfiles import RegistroDePerfiles, ViolacionDeAlcance


class ClienteDeControl(Protocol):
    def reclamar(self) -> dict[str, Any] | None: ...

    def publicar_rechazo(self, trabajo: dict[str, Any], motivo: str) -> None: ...

    def publicar_resultado(self, trabajo: dict[str, Any], resultado: dict[str, Any]) -> None: ...


class EjecutorContenido(Protocol):
    def ejecutar(self, trabajo: dict[str, Any]) -> dict[str, Any]: ...


@dataclass(frozen=True)
class ResultadoDeCiclo:
    estado: str
    trabajo_id: str | None = None
    motivo: str | None = None


class NodoQuantum:
    def __init__(
        self,
        cliente: ClienteDeControl,
        ejecutor: EjecutorContenido,
        perfiles: RegistroDePerfiles,
    ) -> None:
        self._cliente = cliente
        self._ejecutor = ejecutor
        self._perfiles = perfiles

    def ejecutar_un_ciclo(self) -> ResultadoDeCiclo:
        trabajo = self._cliente.reclamar()
        if trabajo is None:
            return ResultadoDeCiclo("sin_trabajo")
        trabajo_id = str(trabajo.get("id"))
        try:
            perfil = self._perfiles.obtener(str(trabajo.get("perfil_ejecucion")))
            perfil.validar(trabajo)
        except ViolacionDeAlcance as error:
            motivo = str(error)
            self._cliente.publicar_rechazo(trabajo, motivo)
            return ResultadoDeCiclo("rechazado", trabajo_id, motivo)

        resultado = self._ejecutor.ejecutar(trabajo)
        self._cliente.publicar_resultado(trabajo, resultado)
        return ResultadoDeCiclo("completado", trabajo_id)
