"""Adaptador local para Amazon Bedrock mediante la AWS CLI.

Usa ``aws bedrock-runtime converse`` con argumentos estructurados y sin
``shell``. La AWS CLI firma la petición con la sesión local: QuantumCore no
lee, copia ni guarda claves de AWS.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Mapping

from .adaptador_proveedor import ErrorDeProveedor, Mensaje, Respuesta


def ruta_aws_cli() -> str | None:
    """Devuelve el ejecutable real; nunca construye un comando de shell."""
    return shutil.which("aws")


def region_aws(entorno: Mapping[str, str] | None = None) -> str:
    variables = os.environ if entorno is None else entorno
    return (
        variables.get("AWS_BEDROCK_REGION")
        or variables.get("AWS_REGION")
        or variables.get("AWS_DEFAULT_REGION")
        or ""
    ).strip()


@dataclass(frozen=True)
class AdaptadorAWSCLI:
    region: str
    perfil: str = ""
    nombre: str = "aws-bedrock"
    ejecutable: str = field(default_factory=lambda: ruta_aws_cli() or "aws", repr=False)
    tiempo_maximo_segundos: int = 120

    def __post_init__(self) -> None:
        if not self.region.strip():
            raise ValueError("AWS Bedrock necesita una región")

    def conversar(
        self,
        mensajes: list[Mensaje],
        modelo: str,
        temperatura: float = 0.7,
        maximo_tokens: int = 2048,
    ) -> Respuesta:
        if not mensajes:
            raise ValueError("la conversación no puede estar vacía")
        if not modelo.strip():
            raise ValueError("el modelo de AWS Bedrock es obligatorio")

        sistema = [
            {"text": mensaje.contenido}
            for mensaje in mensajes
            if mensaje.rol == "sistema"
        ]
        turnos = [
            {
                "role": "assistant" if mensaje.rol == "asistente" else "user",
                "content": [{"text": mensaje.contenido}],
            }
            for mensaje in mensajes
            if mensaje.rol != "sistema"
        ]
        if not turnos:
            raise ValueError("AWS Bedrock necesita al menos un turno de usuario o asistente")

        cuerpo: dict[str, object] = {
            "modelId": modelo,
            "messages": turnos,
            "inferenceConfig": {
                "temperature": max(0.0, min(float(temperatura), 1.0)),
                "maxTokens": maximo_tokens,
            },
        }
        if sistema:
            cuerpo["system"] = sistema

        argumentos = [
            self.ejecutable,
            "bedrock-runtime",
            "converse",
            "--cli-input-json",
            json.dumps(cuerpo, ensure_ascii=False, separators=(",", ":")),
            "--region",
            self.region,
            "--output",
            "json",
            "--no-cli-pager",
        ]
        if self.perfil:
            argumentos.extend(["--profile", self.perfil])

        # AWS CLI v2 es un binario congelado de Python: en Windows escribe su
        # salida con la codificación del sistema y muere con «charmap codec
        # can't encode» ante el primer emoji que conteste el modelo. Pasa con
        # cualquier modelo, porque depende del texto, no del proveedor.
        # `PYTHONIOENCODING` no le hace efecto a un binario congelado; el modo
        # UTF-8 del intérprete sí. El resto del entorno se hereda: la CLI lo
        # necesita para encontrar la sesión de AWS.
        entorno = {**os.environ, "PYTHONUTF8": "1"}

        try:
            proceso = subprocess.run(
                argumentos,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.tiempo_maximo_segundos,
                check=False,
                shell=False,
                env=entorno,
            )
        except FileNotFoundError as error:
            raise ErrorDeProveedor("AWS CLI no está instalada o no está en PATH") from error
        except subprocess.TimeoutExpired as error:
            raise ErrorDeProveedor("AWS Bedrock agotó el tiempo de espera") from error

        if proceso.returncode != 0:
            detalle = (proceso.stderr or proceso.stdout or "error sin detalle").strip()[:800]
            pista = " Ejecutá `aws login` y configurá AWS_BEDROCK_REGION." if (
                "expired" in detalle.lower()
                or "credentials" in detalle.lower()
                or "not found" in detalle.lower()
            ) else ""
            raise ErrorDeProveedor(f"AWS CLI falló: {detalle}.{pista}")

        try:
            datos = json.loads(proceso.stdout)
            contenido = datos["output"]["message"]["content"]
            texto = "".join(
                parte.get("text", "") for parte in contenido if isinstance(parte, dict)
            )
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            raise ErrorDeProveedor("AWS Bedrock devolvió una respuesta inválida") from error
        if not texto:
            raise ErrorDeProveedor("AWS Bedrock devolvió una respuesta sin texto")

        uso = datos.get("usage") or {}
        return Respuesta(
            texto=texto,
            modelo=modelo,
            proveedor=self.nombre,
            tokens_entrada=int(uso.get("inputTokens") or 0),
            tokens_salida=int(uso.get("outputTokens") or 0),
            detalle={
                "tokens_totales": int(uso.get("totalTokens") or 0),
                "latencia_ms": int((datos.get("metrics") or {}).get("latencyMs") or 0),
                "motivo_cierre": datos.get("stopReason"),
            },
        )
