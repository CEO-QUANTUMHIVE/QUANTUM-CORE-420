"""Adaptador para cualquier proveedor con API compatible con OpenAI.

Cubre con un solo adaptador a Groq, OpenRouter, OpenAI, Azure OpenAI,
Alibaba DashScope, Together, Fireworks, DeepSeek, xAI, Ollama local y
cualquier otro que exponga `/chat/completions`. Lo único que cambia entre
ellos es la URL base, la clave y el nombre del modelo.

No se agrega una dependencia nueva: se usa `urllib`, igual que el resto del
núcleo.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from .adaptador_proveedor import ErrorDeProveedor, Mensaje, Respuesta

ROLES_API = {"sistema": "system", "usuario": "user", "asistente": "assistant"}
TIEMPO_LIMITE_SEGUNDOS = 120


@dataclass(frozen=True)
class AdaptadorCompatibleOpenAI:
    """Habla el dialecto `/chat/completions` de OpenAI.

    Args:
        nombre: identificador del proveedor en el registro, p. ej. 'groq'.
        url_base: raíz de la API, sin `/chat/completions`.
        clave: credencial del proveedor. No aparece en `repr`.
        cabeceras_extra: cabeceras propias del proveedor, si las necesita.
        plantilla_url: para proveedores que meten el modelo en la ruta en vez
            de en el cuerpo. Se formatea con `modelo`. Azure es el caso: ahí el
            «modelo» es el nombre del despliegue y va adentro de la URL.
    """

    nombre: str
    url_base: str
    clave: str = field(repr=False)
    cabeceras_extra: dict[str, str] = field(default_factory=dict)
    plantilla_url: str = ""

    def conversar(
        self,
        mensajes: list[Mensaje],
        modelo: str,
        temperatura: float = 0.7,
        maximo_tokens: int = 2048,
    ) -> Respuesta:
        if not mensajes:
            raise ValueError("la conversación no puede estar vacía")

        cuerpo = {
            "model": modelo,
            "messages": [
                {"role": ROLES_API[m.rol], "content": m.contenido} for m in mensajes
            ],
            "temperature": temperatura,
            "max_tokens": maximo_tokens,
        }

        cabeceras = {
            "Authorization": f"Bearer {self.clave}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            # Sin esto, `urllib` se anuncia como «Python-urllib/3.x» y el
            # escudo de Cloudflare que tienen adelante varios proveedores
            # devuelve 403 «browser_signature_banned» antes de que la petición
            # llegue a la API. La clave es válida; lo que rechazan es el
            # cliente. Identificarse con nombre propio lo resuelve.
            "User-Agent": "QuantumCore/1.0 (+https://github.com/CEO-QUANTUMHIVE)",
            **self.cabeceras_extra,
        }

        destino = (
            self.plantilla_url.format(modelo=modelo)
            if self.plantilla_url
            else self.url_base.rstrip("/") + "/chat/completions"
        )

        peticion = urllib.request.Request(
            destino,
            data=json.dumps(cuerpo).encode(),
            method="POST",
            headers=cabeceras,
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
        opciones = datos.get("choices") or []
        if not opciones:
            raise ErrorDeProveedor(f"{self.nombre}: respuesta sin opciones")

        texto = (opciones[0].get("message") or {}).get("content")
        if not isinstance(texto, str):
            raise ErrorDeProveedor(f"{self.nombre}: respuesta sin contenido de texto")

        uso = datos.get("usage") or {}
        return Respuesta(
            texto=texto,
            modelo=datos.get("model") or modelo,
            proveedor=self.nombre,
            tokens_entrada=int(uso.get("prompt_tokens") or 0),
            tokens_salida=int(uso.get("completion_tokens") or 0),
            detalle={"motivo_fin": opciones[0].get("finish_reason")},
        )
