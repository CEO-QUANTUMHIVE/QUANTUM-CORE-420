"""Adaptador de Google Gemini.

Gemini no usa el dialecto de OpenAI: los turnos van en `contents`, el rol del
asistente se llama `model` y el mensaje de sistema viaja aparte en
`systemInstruction`. Por eso tiene su propio adaptador.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from .adaptador_proveedor import ErrorDeProveedor, Mensaje, Respuesta

URL_BASE = "https://generativelanguage.googleapis.com/v1beta"
TIEMPO_LIMITE_SEGUNDOS = 120


@dataclass(frozen=True)
class AdaptadorGemini:
    """Habla `generateContent`, en su versión pública o la de Vertex.

    Vertex usa el mismo cuerpo pero otra URL y otra autenticación: en vez de
    la clave de API va un token de gcloud como Bearer.
    """

    nombre: str = "gemini"
    clave: str = field(default="", repr=False)
    url_base: str = URL_BASE
    proyecto: str = ""
    region: str = ""

    @property
    def es_vertex(self) -> bool:
        return bool(self.proyecto)

    def conversar(
        self,
        mensajes: list[Mensaje],
        modelo: str,
        temperatura: float = 0.7,
        maximo_tokens: int = 2048,
    ) -> Respuesta:
        if not mensajes:
            raise ValueError("la conversación no puede estar vacía")

        sistema = [m.contenido for m in mensajes if m.rol == "sistema"]
        turnos = [
            {
                "role": "model" if m.rol == "asistente" else "user",
                "parts": [{"text": m.contenido}],
            }
            for m in mensajes
            if m.rol != "sistema"
        ]
        if not turnos:
            raise ValueError("la conversación necesita al menos un turno de usuario")

        cuerpo: dict = {
            "contents": turnos,
            "generationConfig": {
                "temperature": temperatura,
                "maxOutputTokens": maximo_tokens,
            },
        }
        if sistema:
            cuerpo["systemInstruction"] = {"parts": [{"text": "\n\n".join(sistema)}]}

        # La clave va en cabecera, no en la URL: una URL con credencial
        # termina en registros, historiales y capturas.
        if self.es_vertex:
            region = self.region or "us-east4"
            url = (
                f"https://{region}-aiplatform.googleapis.com/v1/projects/"
                f"{self.proyecto}/locations/{region}/publishers/google/models/"
                f"{urllib.parse.quote(modelo)}:generateContent"
            )
            autenticacion = {"Authorization": f"Bearer {self.clave}"}
        else:
            url = f"{self.url_base.rstrip('/')}/models/{urllib.parse.quote(modelo)}:generateContent"
            autenticacion = {"x-goog-api-key": self.clave}

        peticion = urllib.request.Request(
            url,
            data=json.dumps(cuerpo).encode(),
            method="POST",
            headers={
                **autenticacion,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )

        try:
            with urllib.request.urlopen(peticion, timeout=TIEMPO_LIMITE_SEGUNDOS) as r:
                datos = json.loads(r.read())
        except urllib.error.HTTPError as error:
            detalle = error.read().decode(errors="replace")[:500]
            raise ErrorDeProveedor(f"{self.nombre}_{error.code}: {detalle}") from error
        except Exception as error:
            raise ErrorDeProveedor(f"{self.nombre}_error_red: {error}") from error

        return self._interpretar(datos, modelo)

    def _interpretar(self, datos: dict, modelo: str) -> Respuesta:
        candidatos = datos.get("candidates") or []
        if not candidatos:
            motivo = (datos.get("promptFeedback") or {}).get("blockReason")
            raise ErrorDeProveedor(
                f"{self.nombre}: sin candidatos"
                + (f" (bloqueado: {motivo})" if motivo else "")
            )

        partes = ((candidatos[0].get("content") or {}).get("parts")) or []
        texto = "".join(p.get("text", "") for p in partes)
        if not texto:
            raise ErrorDeProveedor(f"{self.nombre}: respuesta sin texto")

        uso = datos.get("usageMetadata") or {}
        return Respuesta(
            texto=texto,
            modelo=modelo,
            proveedor=self.nombre,
            tokens_entrada=int(uso.get("promptTokenCount") or 0),
            tokens_salida=int(uso.get("candidatesTokenCount") or 0),
            detalle={"motivo_fin": candidatos[0].get("finishReason")},
        )
