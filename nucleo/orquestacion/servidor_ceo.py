"""El CEO de un departamento, atendiendo por HTTP.

Hasta acá un CEO era un proceso que reclamaba trabajo de la base y lo
ejecutaba: hablaba él, nadie le hablaba a él. Para que el panel pueda
consultarle algo —o pedirle una acción sin pasar por la cola— hace falta la
otra mitad.

El contrato ya estaba escrito del lado del cliente, en `AdaptadorOpenCode`:

    GET  /v1/departamentos/{id}/descripcion
    POST /v1/consultas   {departamento_id, recurso, parametros}
    POST /v1/acciones    {departamento_id, accion, control}

con `Authorization: Bearer <token>`. Esto lo implementa y nada más. Las
reglas de identidad, permisos y auditoría siguen en QuantumCore (§17.2): un
CEO expuesto no es una puerta trasera al plano de control.

Fronteras que se hacen cumplir acá:

- Atiende **un** departamento. Un pedido para otro se rechaza aunque traiga
  el token correcto.
- El token se compara en tiempo constante y nunca se escribe en un registro.
- Escucha en `127.0.0.1` salvo que se le diga otra cosa: exponerlo a la red
  es una decisión aparte, no el valor por omisión.
- Si el agente falla, al que preguntó le llega que falló y nada más. El
  detalle queda del lado del servidor.
"""

from __future__ import annotations

import hmac
import json
import logging
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Protocol

TAMANO_MAXIMO_CUERPO = 1_000_000  # un megabyte alcanza y sobra para un control

registro = logging.getLogger("quantumcore.servidor_ceo")


class Ejecutor(Protocol):
    def ejecutar(self, trabajo: dict[str, Any]) -> dict[str, Any]: ...


def crear_servidor(
    departamento_id: str,
    codigo: str,
    token: str,
    ejecutor: Ejecutor,
    consultar: Callable[[str, dict[str, Any]], dict[str, Any]],
    puerto: int = 0,
    direccion: str = "127.0.0.1",
) -> ThreadingHTTPServer:
    """Arma el servidor. No lo arranca: eso lo decide quien lo llama."""
    if not token:
        raise ValueError("el CEO no atiende sin token: sería una puerta abierta")

    class Manejador(BaseHTTPRequestHandler):
        # El registro por omisión escribe la petición entera en stderr. Se
        # apaga: no queremos rutas ni cabeceras dando vueltas.
        def log_message(self, formato: str, *argumentos: Any) -> None:
            registro.debug("%s - %s", self.address_string(), formato % argumentos)

        # ── Salidas ───────────────────────────────────────────────────────

        def _responder(self, codigo_http: int, cuerpo: dict[str, Any]) -> None:
            datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo_http)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def _error(self, codigo_http: int, motivo: str) -> None:
            self._responder(codigo_http, {"error": motivo})

        # ── Entradas ──────────────────────────────────────────────────────

        def _autorizado(self) -> bool:
            cabecera = self.headers.get("Authorization", "")
            if not cabecera.startswith("Bearer "):
                return False
            # Tiempo constante: comparar con `==` filtra el token de a un byte.
            return hmac.compare_digest(cabecera[len("Bearer "):], token)

        def _cuerpo(self) -> dict[str, Any] | None:
            largo = int(self.headers.get("Content-Length") or 0)
            if largo <= 0 or largo > TAMANO_MAXIMO_CUERPO:
                return None
            try:
                datos = json.loads(self.rfile.read(largo).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None
            return datos if isinstance(datos, dict) else None

        def _es_mio(self, cuerpo: dict[str, Any]) -> bool:
            return str(cuerpo.get("departamento_id") or "") == departamento_id

        # ── Rutas ─────────────────────────────────────────────────────────

        def do_GET(self) -> None:  # noqa: N802  (lo impone http.server)
            if not self._autorizado():
                self._error(401, "no_autorizado")
                return
            if self.path == f"/v1/departamentos/{departamento_id}/descripcion":
                self._responder(200, {
                    "departamento_id": departamento_id,
                    "codigo": codigo,
                    "agente": "ceo-departamental",
                    "capacidades": ["describir", "consultar", "accionar"],
                })
                return
            self._error(404, "ruta_desconocida")

        def do_POST(self) -> None:  # noqa: N802
            if not self._autorizado():
                self._error(401, "no_autorizado")
                return
            if self.path not in {"/v1/consultas", "/v1/acciones"}:
                self._error(404, "ruta_desconocida")
                return

            cuerpo = self._cuerpo()
            if cuerpo is None:
                self._error(400, "cuerpo_invalido")
                return
            if not self._es_mio(cuerpo):
                # Con el token correcto pero otro departamento: no es un
                # problema de credencial, es que este CEO no lo atiende.
                self._error(403, "departamento_ajeno")
                return

            if self.path == "/v1/consultas":
                self._consultar(cuerpo)
            else:
                self._accionar(cuerpo)

        def _consultar(self, cuerpo: dict[str, Any]) -> None:
            recurso = str(cuerpo.get("recurso") or "")
            parametros = cuerpo.get("parametros")
            if not recurso or not isinstance(parametros, dict):
                self._error(400, "consulta_incompleta")
                return
            try:
                self._responder(200, consultar(recurso, parametros))
            except Exception:
                registro.exception("falló la consulta «%s»", recurso)
                self._error(500, "consulta_fallida")

        def _accionar(self, cuerpo: dict[str, Any]) -> None:
            accion = str(cuerpo.get("accion") or "")
            control = cuerpo.get("control")
            if not accion or not isinstance(control, dict):
                self._error(400, "accion_incompleta")
                return
            try:
                salida = ejecutor.ejecutar({
                    "departamento_id": departamento_id,
                    "titulo": accion,
                    "instruccion_control": {"accion": accion, **control},
                })
            except Exception:
                # El detalle queda acá. Al que preguntó le llega que falló.
                registro.exception("falló la acción «%s»", accion)
                self._error(500, "accion_fallida")
                return
            self._responder(200, salida)

    return ThreadingHTTPServer((direccion, puerto), Manejador)
