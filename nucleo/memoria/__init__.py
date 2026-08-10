"""Memoria unificada y construcción segura de contexto."""

from .constructor_de_contexto import (
    AutoridadContexto,
    ConstructorDeContexto,
    ElementoMemoria,
)
from .embedding_local import DIMENSIONES, MODELO_LOCAL, generar_embedding_local

__all__ = [
    "AutoridadContexto",
    "ConstructorDeContexto",
    "DIMENSIONES",
    "ElementoMemoria",
    "MODELO_LOCAL",
    "generar_embedding_local",
]
