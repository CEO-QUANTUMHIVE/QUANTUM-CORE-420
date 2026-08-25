"""Adaptador HTTP exacto para el CEO de Fábrica de Agentes.

El CEO departamental no usa el sobre genérico de OpenCode. Sus consultas
reciben ``tipo``, ``tenant`` y ``correlacion_id``; sus acciones reciben una
solicitud de trabajo plana y completa. Este adaptador traduce sólo ese
contrato y falla cerrado cuando QuantumCore no entrega todos los controles.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

CODIGO_DEPARTAMENTO = "fabrica-de-agentes"
TIEMPO_LIMITE_SEGUNDOS = 15
CAMPOS_CONSULTA = frozenset({"tenant", "correlacion_id"})
CAMPOS_ACCION_REQUERIDOS = frozenset(
    {
        "trabajo_id",
        "clave_idempotencia",
        "departamento",
        "repositorio",
        "tipo_trabajo",
        "titulo",
        "objetivo",
        "resultado_esperado",
        "rama",
        "worker",
        "cerebro",
        "modelo",
        "tiempo_maximo_segundos",
        "presupuesto_maximo_usd",
        "herramientas_permitidas",
        "auditoria",
    }
)


class ErrorDeContratoFabrica(ValueError):
    """QuantumCore intentó ampliar o omitir el contrato departamental."""


class ErrorDeConexionFabrica(RuntimeError):
    """El CEO no respondió o devolvió un error de transporte."""


@dataclass(frozen=True)
class AdaptadorFabricaDeAgentes:
    endpoint: str
    token: str = field(repr=False)
    token_actor: str | None = field(default=None, repr=False)

    def describir(self) -> dict[str, Any]:
        return self._pedir(
            "GET", f"/v1/departamentos/{CODIGO_DEPARTAMENTO}/descripcion", None
        )

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(recurso, str) or not recurso.strip():
            raise ErrorDeContratoFabrica("tipo_consulta_invalido")
        if not isinstance(parametros, dict) or not set(parametros).issubset(CAMPOS_CONSULTA):
            raise ErrorDeContratoFabrica("parametros_consulta_no_permitidos")
        cuerpo = {"tipo": recurso, **parametros}
        return self._pedir("POST", "/v1/consultas", cuerpo)

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(control, dict):
            raise ErrorDeContratoFabrica("control_accion_invalido")
        faltantes = CAMPOS_ACCION_REQUERIDOS - set(control)
        if faltantes:
            raise ErrorDeContratoFabrica(
                "solicitud_accion_incompleta:" + ",".join(sorted(faltantes))
            )
        if control.get("departamento") != CODIGO_DEPARTAMENTO:
            raise ErrorDeContratoFabrica("departamento_incorrecto")
        if control.get("tipo_trabajo") != accion:
            raise ErrorDeContratoFabrica("tipo_trabajo_no_coincide")
        return self._pedir("POST", "/v1/acciones", dict(control))

    def _pedir(
        self, metodo: str, ruta: str, cuerpo: dict[str, Any] | None
    ) -> dict[str, Any]:
        url = self.endpoint.rstrip("/") + ruta
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.token_actor:
            headers["X-QuantumCore-Actor-Token"] = self.token_actor
        peticion = urllib.request.Request(
            url,
            data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
            method=metodo,
            headers=headers,
        )
        try:
            with urllib.request.urlopen(
                peticion, timeout=TIEMPO_LIMITE_SEGUNDOS
            ) as respuesta:
                datos = json.loads(respuesta.read())
        except urllib.error.HTTPError as error:
            detalle = error.read().decode(errors="replace")[:500]
            raise ErrorDeConexionFabrica(
                f"ceo_fabrica_{error.code}: {detalle}"
            ) from error
        except ErrorDeConexionFabrica:
            raise
        except Exception as error:
            raise ErrorDeConexionFabrica(f"error_red: {error}") from error
        if not isinstance(datos, dict):
            raise ErrorDeConexionFabrica("respuesta_no_estructurada")
        return datos
