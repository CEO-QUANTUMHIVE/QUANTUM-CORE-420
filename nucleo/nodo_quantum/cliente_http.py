"""Cliente HTTPS saliente de NodoQuantum.

El token se obtiene mediante una función en cada petición; no se persiste y el
cliente solo conoce rutas cerradas del contrato v1.
"""

from __future__ import annotations

import json
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ErrorDeTransporte(RuntimeError):
    pass


class ClienteNodoQuantumHTTP:
    def __init__(
        self,
        base_url: str,
        nodo_id: str,
        departamento_id: str,
        repositorio_id: str,
        obtener_token: Callable[[], str],
        timeout_segundos: int = 10,
    ) -> None:
        if not base_url.startswith("https://"):
            raise ValueError("NodoQuantum exige HTTPS")
        self._base = base_url.rstrip("/")
        self._nodo_id = nodo_id
        self._departamento_id = departamento_id
        self._repositorio_id = repositorio_id
        self._obtener_token = obtener_token
        self._timeout = timeout_segundos

    def reclamar(self) -> dict[str, Any] | None:
        respuesta = self._enviar(
            "/v1/trabajos/reclamar",
            {
                "nodo_id": self._nodo_id,
                "departamento_id": self._departamento_id,
                "repositorio_id": self._repositorio_id,
            },
        )
        trabajo = respuesta.get("trabajo")
        if trabajo is not None:
            trabajo["_token_reserva"] = respuesta["token_reserva"]
        return trabajo

    def publicar_rechazo(self, trabajo: dict[str, Any], motivo: str) -> None:
        self._enviar(
            "/v1/trabajos/rechazar",
            {
                "departamento_id": self._departamento_id,
                "nodo_id": self._nodo_id,
                "trabajo_id": trabajo["id"],
                "token_reserva": trabajo["_token_reserva"],
                "motivo": motivo,
            },
        )

    def publicar_resultado(self, trabajo: dict[str, Any], resultado: dict[str, Any]) -> None:
        self._enviar(
            "/v1/trabajos/completar",
            {
                "departamento_id": self._departamento_id,
                "nodo_id": self._nodo_id,
                "trabajo_id": trabajo["id"],
                "token_reserva": trabajo["_token_reserva"],
                "resumen": resultado["resumen"],
                "evidencias": resultado["evidencias"],
                "resultado": resultado,
            },
        )

    def _enviar(self, ruta: str, datos: dict[str, Any]) -> dict[str, Any]:
        token = self._obtener_token()
        if len(token) < 20:
            raise ErrorDeTransporte("credencial breve ausente o inválida")
        solicitud = Request(
            self._base + ruta,
            data=json.dumps(datos, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-Quantum-Nodo": self._nodo_id,
            },
            method="POST",
        )
        try:
            with urlopen(solicitud, timeout=self._timeout) as respuesta:
                return json.loads(respuesta.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
            raise ErrorDeTransporte(f"falló {ruta}: {type(error).__name__}") from error
