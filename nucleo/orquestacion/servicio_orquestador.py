"""Frontera de aplicación para trabajos durables.

El servicio no conserva colas en memoria. Delega cada transición atómica a la
base y exige siempre un alcance departamental explícito.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Any, Protocol
from uuid import UUID


class RepositorioDeTrabajos(Protocol):
    def crear_trabajo(self, **datos: Any) -> dict[str, Any]: ...

    def reclamar_trabajo(self, **datos: Any) -> dict[str, Any] | None: ...

    def renovar_reserva(self, **datos: Any) -> bool: ...

    def publicar_avance(self, **datos: Any) -> bool: ...

    def completar_trabajo(self, **datos: Any) -> UUID | None: ...


@dataclass(frozen=True)
class SolicitudDeTrabajo:
    objetivo_id: UUID
    departamento_id: UUID
    repositorio_id: UUID | None
    titulo: str
    instruccion_control: dict[str, Any]
    criterios_aceptacion: list[dict[str, Any] | str]
    perfil_ejecucion: str
    alcance: dict[str, Any]
    clave_idempotencia: str
    prioridad: int = 50


def huella_token(token: str) -> str:
    if len(token) < 32:
        raise ValueError("el token de reserva debe tener al menos 32 caracteres")
    return sha256(token.encode("utf-8")).hexdigest()


def huella_contenido(contenido: Any) -> str:
    canonico = json.dumps(contenido, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonico.encode("utf-8")).hexdigest()


class ServicioOrquestador:
    def __init__(self, repositorio: RepositorioDeTrabajos) -> None:
        self._repositorio = repositorio

    def crear_trabajo(self, solicitud: SolicitudDeTrabajo) -> dict[str, Any]:
        self._validar_solicitud(solicitud)
        return self._repositorio.crear_trabajo(
            objetivo_id=solicitud.objetivo_id,
            departamento_id=solicitud.departamento_id,
            repositorio_id=solicitud.repositorio_id,
            titulo=solicitud.titulo,
            instruccion_control=solicitud.instruccion_control,
            criterios=solicitud.criterios_aceptacion,
            perfil_ejecucion=solicitud.perfil_ejecucion,
            alcance=solicitud.alcance,
            clave_idempotencia=solicitud.clave_idempotencia,
            prioridad=solicitud.prioridad,
        )

    def reclamar_trabajo(
        self,
        *,
        departamento_id: UUID,
        repositorio_id: UUID,
        agente_id: UUID | None,
        nodo_id: UUID | None,
        token_reserva: str,
    ) -> dict[str, Any] | None:
        if agente_id is None and nodo_id is None:
            raise ValueError("el reclamo requiere agente o nodo")
        return self._repositorio.reclamar_trabajo(
            departamento_id=departamento_id,
            repositorio_id=repositorio_id,
            agente_id=agente_id,
            nodo_id=nodo_id,
            huella_token=huella_token(token_reserva),
        )

    def renovar_reserva(self, trabajo_id: UUID, token_reserva: str) -> bool:
        return self._repositorio.renovar_reserva(
            trabajo_id=trabajo_id, huella_token=huella_token(token_reserva)
        )

    def publicar_avance(
        self, trabajo_id: UUID, token_reserva: str, avance: dict[str, Any]
    ) -> bool:
        return self._repositorio.publicar_avance(
            trabajo_id=trabajo_id,
            huella_token=huella_token(token_reserva),
            avance=avance,
        )

    def completar_trabajo(
        self,
        trabajo_id: UUID,
        token_reserva: str,
        resumen: str,
        evidencias: list[dict[str, Any]],
        resultado: dict[str, Any],
    ) -> UUID | None:
        if not resumen.strip() or not evidencias:
            raise ValueError("la entrega requiere resumen y evidencia")
        return self._repositorio.completar_trabajo(
            trabajo_id=trabajo_id,
            huella_token=huella_token(token_reserva),
            resumen=resumen,
            evidencias=evidencias,
            resultado=resultado,
        )

    @staticmethod
    def _validar_solicitud(solicitud: SolicitudDeTrabajo) -> None:
        if not solicitud.titulo.strip():
            raise ValueError("el trabajo requiere título")
        if not 0 <= solicitud.prioridad <= 100:
            raise ValueError("la prioridad debe estar entre 0 y 100")
        if len(solicitud.clave_idempotencia) < 8:
            raise ValueError("la clave de idempotencia es demasiado corta")
        if "@v" not in solicitud.perfil_ejecucion:
            raise ValueError("el perfil debe ser fijo y versionado")
        if not solicitud.criterios_aceptacion:
            raise ValueError("el trabajo requiere criterios de aceptación")
        campos_prohibidos = {"token", "password", "contrasena", "contraseña", "secreto", "api_key"}
        serializado = json.dumps(solicitud.instruccion_control, ensure_ascii=False).lower()
        if any(f'"{campo}"' in serializado for campo in campos_prohibidos):
            raise ValueError("el control no puede contener secretos")
