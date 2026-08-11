"""Contrato común de un proveedor de modelos.

El orquestador pide una capacidad —conversar— y no conoce marcas. Cada
proveedor se incorpora con un adaptador que traduce este contrato al suyo.
Cambiar de proveedor no debe tocar `ServicioOrquestador` (§21, puerta de la
Fase 8).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class Mensaje:
    """Un turno de conversación.

    `rol` es 'sistema', 'usuario' o 'asistente'. Se usan los nombres en
    español; cada adaptador los traduce al vocabulario de su API.
    """

    rol: str
    contenido: str

    def __post_init__(self) -> None:
        if self.rol not in {"sistema", "usuario", "asistente"}:
            raise ValueError(f"rol desconocido: {self.rol}")


@dataclass(frozen=True)
class Respuesta:
    texto: str
    modelo: str
    proveedor: str
    tokens_entrada: int = 0
    tokens_salida: int = 0
    detalle: dict[str, Any] = field(default_factory=dict)


class ErrorDeProveedor(RuntimeError):
    """El proveedor falló o no está disponible."""


@runtime_checkable
class AdaptadorDeProveedor(Protocol):
    """Traduce el contrato común al de un proveedor concreto."""

    def conversar(
        self,
        mensajes: list[Mensaje],
        modelo: str,
        temperatura: float = 0.7,
        maximo_tokens: int = 2048,
    ) -> Respuesta:
        """Devuelve la respuesta del modelo a una conversación."""
        ...
