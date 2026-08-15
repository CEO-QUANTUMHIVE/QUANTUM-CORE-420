"""Adaptador de un agente de código que vive en otra máquina, por SSH.

Sirve para OpenCode, Claude Code o Codex corriendo en una VM: el de Fábrica
Web, por ejemplo. Arma la misma petición que el adaptador local y la ejecuta
allá.

DESVIACIÓN DECLARADA respecto del plan maestro. §5.5 y §9.3 dicen que toda
conexión es **saliente** desde el departamento hacia el núcleo, para que
QuantumCore nunca necesite alcanzar una máquina que puede estar apagada o
detrás de una red doméstica. SSH invierte esa dirección y por lo tanto:

- exige que la VM esté encendida y alcanzable en el momento de delegar;
- no sobrevive a NAT ni a IP dinámica sin configuración extra;
- si la VM está caída, la delegación falla en vez de quedar encolada.

Es aceptable para una máquina propia con dirección fija, y es mucho más simple
que levantar un NodoQuantum. Para producción, o para un departamento que puede
estar apagado, corresponde el NodoQuantum con consulta saliente.

La petición viaja por la entrada estándar, no en la línea de comandos: un
texto de varios kilobytes con comillas y saltos de línea se rompe al citarlo
en un shell remoto, y además quedaría en el historial de procesos de la VM.

Autenticación por clave solamente. Nunca se manejan contraseñas.
"""

from __future__ import annotations

import json
import shlex
import subprocess
from dataclasses import dataclass, field
from typing import Any

from .peticion_de_agente import armar_consulta, armar_peticion

TIEMPO_LIMITE_POR_DEFECTO = 1800


class ErrorDeAgenteRemoto(RuntimeError):
    """No se pudo alcanzar la máquina o el agente falló allá."""


@dataclass(frozen=True)
class AdaptadorAgenteSSH:
    """Ejecuta un agente de código en una máquina remota.

    Args:
        departamento_id: departamento dueño de esa máquina.
        anfitrion: destino SSH, con o sin usuario (`sergio@10.0.0.5`).
        directorio: ruta del repositorio en la máquina remota.
        prefijo_rama: único prefijo donde el agente puede escribir.
        comando_agente: cómo se invoca el agente allá. Recibe la petición por
            entrada estándar. Por defecto, OpenCode.
        clave_ssh: ruta a la clave privada. Si es vacía, usa la del usuario.
        puerto: puerto SSH.
    """

    departamento_id: str
    anfitrion: str
    directorio: str
    prefijo_rama: str
    comando_agente: str = "opencode run --format json -"
    clave_ssh: str = ""
    puerto: int = 22
    tiempo_limite: int = TIEMPO_LIMITE_POR_DEFECTO
    opciones_ssh: tuple[str, ...] = field(
        default=(
            "-o", "BatchMode=yes",              # nunca pedir contraseña
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "ConnectTimeout=15",
        )
    )

    # ── Contrato de departamento ──────────────────────────────────────────

    def describir(self) -> dict[str, Any]:
        return {
            "departamento_id": self.departamento_id,
            "agente": self.comando_agente.split()[0],
            "transporte": "ssh",
            "anfitrion": self.anfitrion,
            "directorio": self.directorio,
            "prefijo_rama": self.prefijo_rama,
            "capacidades": ["describir", "consultar", "accionar"],
            "aviso": "conexión entrante: la máquina debe estar encendida",
        }

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        return self._ejecutar(armar_consulta(recurso, parametros))

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        return self._ejecutar(armar_peticion(accion, control, self.prefijo_rama))

    # ── Interno ───────────────────────────────────────────────────────────

    def _argumentos(self) -> list[str]:
        argumentos = ["ssh", *self.opciones_ssh, "-p", str(self.puerto)]
        if self.clave_ssh:
            argumentos += ["-i", self.clave_ssh]
        argumentos.append(self.anfitrion)
        # El `cd` se cita para que un directorio con espacios no rompa el shell
        # remoto. El agente lee la petición de la entrada estándar.
        argumentos.append(f"cd {shlex.quote(self.directorio)} && {self.comando_agente}")
        return argumentos

    def _ejecutar(self, peticion: str) -> dict[str, Any]:
        try:
            proceso = subprocess.run(
                self._argumentos(),
                input=peticion,
                capture_output=True,
                text=True,
                timeout=self.tiempo_limite,
            )
        except subprocess.TimeoutExpired as error:
            raise ErrorDeAgenteRemoto(
                f"{self.anfitrion}: superó {self.tiempo_limite} s"
            ) from error
        except FileNotFoundError as error:
            raise ErrorDeAgenteRemoto("no se encontró el ejecutable «ssh»") from error

        if proceso.returncode != 0:
            detalle = (proceso.stderr or proceso.stdout or "").strip()[:500]
            if proceso.returncode == 255:
                raise ErrorDeAgenteRemoto(
                    f"no se pudo conectar a {self.anfitrion}: {detalle}. "
                    "¿La máquina está encendida y la clave autorizada?"
                )
            raise ErrorDeAgenteRemoto(f"agente_remoto_salida_{proceso.returncode}: {detalle}")

        return self._interpretar(proceso.stdout)

    def _interpretar(self, salida: str) -> dict[str, Any]:
        texto = salida.strip()
        if not texto:
            raise ErrorDeAgenteRemoto(f"{self.anfitrion}: el agente no devolvió nada")

        try:
            datos = json.loads(texto)
        except json.JSONDecodeError:
            # Un agente que no habla JSON igual sirve: su texto es el resultado.
            return {"estado": "completada", "resultado": texto, "formato": "texto"}

        if not isinstance(datos, dict):
            return {"estado": "completada", "resultado": texto, "formato": "texto"}

        fallo = bool(datos.get("is_error")) or datos.get("error") is not None
        return {
            "estado": "fallida" if fallo else "completada",
            "resultado": datos.get("result") or datos.get("output") or texto,
            "sesion_id": datos.get("session_id"),
            "costo_usd": datos.get("total_cost_usd", 0.0),
            "formato": "json",
        }
