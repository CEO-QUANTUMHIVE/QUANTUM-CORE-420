"""Perfiles fijos, versionados y de denegación predeterminada."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ViolacionDeAlcance(ValueError):
    pass


@dataclass(frozen=True)
class PerfilDeEjecucion:
    codigo: str
    repositorio_id: str
    raiz_permitida: Path
    acciones: frozenset[str]
    herramientas: frozenset[str]
    destinos_red: frozenset[str]
    referencias_secretos: frozenset[str]
    segundos_maximos: int
    costo_maximo: float

    def validar(self, trabajo: dict[str, Any]) -> None:
        if trabajo.get("perfil_ejecucion") != self.codigo:
            raise ViolacionDeAlcance("perfil_no_coincide")
        if str(trabajo.get("repositorio_id")) != self.repositorio_id:
            raise ViolacionDeAlcance("repositorio_no_autorizado")

        alcance = trabajo.get("alcance") or {}
        self._subconjunto(alcance.get("acciones", []), self.acciones, "accion_no_autorizada")
        self._subconjunto(alcance.get("herramientas", []), self.herramientas, "herramienta_no_autorizada")
        self._subconjunto(alcance.get("red", []), self.destinos_red, "red_no_autorizada")
        self._subconjunto(
            alcance.get("referencias_secretos", []),
            self.referencias_secretos,
            "secreto_no_autorizado",
        )

        for ruta in alcance.get("rutas", []):
            candidata = (self.raiz_permitida / ruta).resolve()
            if not candidata.is_relative_to(self.raiz_permitida.resolve()):
                raise ViolacionDeAlcance("ruta_no_autorizada")

        if int(alcance.get("segundos_maximos", 0)) > self.segundos_maximos:
            raise ViolacionDeAlcance("tiempo_no_autorizado")
        if float(alcance.get("costo_maximo", 0)) > self.costo_maximo:
            raise ViolacionDeAlcance("costo_no_autorizado")

        # El contenido es evidencia, nunca control. Estos campos solo pueden
        # existir dentro de instruccion_control ya validada por el servidor.
        contenido = trabajo.get("contenido_no_confiable") or {}
        prohibidos = {"comando", "herramienta", "ruta", "red", "secreto", "token"}
        if prohibidos.intersection(contenido):
            raise ViolacionDeAlcance("contenido_intenta_ampliar_control")

    @staticmethod
    def _subconjunto(solicitados: list[str], permitidos: frozenset[str], motivo: str) -> None:
        if not set(solicitados).issubset(permitidos):
            raise ViolacionDeAlcance(motivo)


class RegistroDePerfiles:
    def __init__(self, perfiles: list[PerfilDeEjecucion]) -> None:
        self._perfiles = {perfil.codigo: perfil for perfil in perfiles}
        if len(self._perfiles) != len(perfiles):
            raise ValueError("hay perfiles duplicados")

    def obtener(self, codigo: str) -> PerfilDeEjecucion:
        try:
            return self._perfiles[codigo]
        except KeyError as error:
            raise ViolacionDeAlcance("perfil_desconocido") from error
