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

    def renovar_reserva(self, trabajo_id: str, segundos: int) -> bool: ...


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

        # La reserva se crea por 5 minutos, pero el perfil permite hasta
        # `segundos_maximos`. Se extiende antes de ejecutar para que un
        # trabajo largo no pierda la reserva a mitad de camino (y se
        # reintente en paralelo). Es best-effort: si no se puede extender, se
        # ejecuta igual y la entrega fallará con la reserva vencida.
        self._cliente.renovar_reserva(trabajo_id, perfil.segundos_maximos)

        # Si el agente falla, el motivo se publica en vez de dejar que la
        # excepción suba. Antes de esto, un agente caído hacía que el trabajo
        # se reclamara, fallara en silencio y volviera a la cola: se agotaban
        # los intentos sin que quedara escrito en ningún lado por qué.
        try:
            resultado = self._ejecutor.ejecutar(trabajo)
        except Exception as error:  # noqa: BLE001 — cualquier falla del agente se informa
            motivo = f"{type(error).__name__}: {error}"[:500]
            self._cliente.publicar_rechazo(trabajo, motivo)
            return ResultadoDeCiclo("fallido", trabajo_id, motivo)

        # Que el ejecutor no haya lanzado no quiere decir que el agente haya
        # trabajado. Un adaptador devuelve estado="fallida" cuando el agente no
        # dejó commit -«sin_cambios»-: eso es un fallo, no un trabajo hecho.
        # Antes esto se publicaba como completado igual, y un arreglo que nunca
        # ocurrió quedaba escrito como terminado. Sólo se completa lo que el
        # adaptador declara terminado; cualquier otro estado es un fallo con su
        # motivo, igual que una excepción.
        if str(resultado.get("estado") or "").strip().lower() == "fallida":
            motivo = str(resultado.get("resumen") or "el agente no dejó trabajo escrito")[:500]
            self._cliente.publicar_rechazo(trabajo, motivo)
            return ResultadoDeCiclo("fallido", trabajo_id, motivo)

        self._cliente.publicar_resultado(trabajo, resultado)
        return ResultadoDeCiclo("completado", trabajo_id)
