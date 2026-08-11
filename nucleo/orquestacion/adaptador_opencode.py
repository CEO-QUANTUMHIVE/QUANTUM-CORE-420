"""Adaptador del CEO departamental basado en OpenCode.

OpenCode expone una API HTTPS desde un NodoQuantum. Este adaptador implementa
`AdaptadorDeDepartamento` sobre esa API: traduce el contrato común al de la
herramienta y nada más.

No interpreta el contenido que transporta, no ejecuta comandos y no deriva
permisos de lo que recibe. El token de servicio llega por constructor, con
alcance y vencimiento administrados fuera de acá; no se lee de una variable
global ni aparece en la representación del objeto ni en las URL.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

TIEMPO_LIMITE_SEGUNDOS = 15


class ErrorDeConexion(RuntimeError):
    """El departamento no respondió o devolvió un error de transporte."""


@dataclass(frozen=True)
class AdaptadorOpenCode:
    endpoint: str
    token: str = field(repr=False)
    departamento_id: str

    def describir(self) -> dict[str, Any]:
        return self._pedir(
            "GET", f"/v1/departamentos/{self.departamento_id}/descripcion", None
        )

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        return self._pedir(
            "POST",
            "/v1/consultas",
            {
                "departamento_id": self.departamento_id,
                "recurso": recurso,
                "parametros": parametros,
            },
        )

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        return self._pedir(
            "POST",
            "/v1/acciones",
            {
                "departamento_id": self.departamento_id,
                "accion": accion,
                "control": control,
            },
        )

    # ── Interno ───────────────────────────────────────────────────────────

    def _pedir(self, metodo: str, ruta: str, cuerpo: dict[str, Any] | None) -> dict[str, Any]:
        url = self.endpoint.rstrip("/") + ruta
        peticion = urllib.request.Request(
            url,
            data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
            method=metodo,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(peticion, timeout=TIEMPO_LIMITE_SEGUNDOS) as respuesta:
                return json.loads(respuesta.read())
        except urllib.error.HTTPError as error:
            detalle = error.read().decode(errors="replace")[:500]
            raise ErrorDeConexion(f"opencode_{error.code}: {detalle}") from error
        except ErrorDeConexion:
            raise
        except Exception as error:
            raise ErrorDeConexion(f"error_red: {error}") from error
