"""Vectorización local determinista para pruebas y operación sin APIs."""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
from math import log1p, sqrt
import re
import unicodedata


DIMENSIONES = 384
MODELO_LOCAL = "hash-palabras-384-v1"


def _normalizar(texto: str) -> list[str]:
    limpio = unicodedata.normalize("NFKC", texto).casefold()
    return re.findall(r"[^\W_]{2,}", limpio, flags=re.UNICODE)


def generar_embedding_local(texto: str) -> tuple[float, ...]:
    """Genera un vector unitario reproducible sin red, modelos ni créditos."""

    frecuencias = Counter(_normalizar(texto))
    vector = [0.0] * DIMENSIONES
    for token, frecuencia in frecuencias.items():
        huella = sha256(token.encode("utf-8")).digest()
        indice = int.from_bytes(huella[:4], "big") % DIMENSIONES
        signo = 1.0 if huella[4] & 1 else -1.0
        vector[indice] += signo * (1.0 + log1p(frecuencia))

    norma = sqrt(sum(valor * valor for valor in vector))
    if norma == 0:
        return tuple(vector)
    return tuple(valor / norma for valor in vector)
