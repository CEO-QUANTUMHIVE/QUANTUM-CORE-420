"""Genera contenido visual con Higgsfield y lo guarda en disco.

Esto es una herramienta, no un departamento. Un departamento es la maquinaria
para delegarle trabajo a un agente que escribe código en un repositorio, con
CEO, memoria y reservas. Pedir una imagen no es eso: es una llamada, una
espera y un archivo.

Cuando el contenido pase de ser para QuantumHive a ser un servicio para
clientes, ahí sí va a necesitar departamento —cuotas por cliente, costos
atribuidos, aislamiento—. Hoy no.

    python herramientas/generar_contenido.py "un gato astronauta, cinematico"
    python herramientas/generar_contenido.py "..." --salida contenido/campana
    python herramientas/generar_contenido.py "..." --crudo   # ver la respuesta

Los archivos de Higgsfield viven al menos siete días, así que se bajan acá
en el momento: una URL guardada es una entrega que mañana no está.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from herramientas.ceo_departamental import leer_variables_del_entorno  # noqa: E402

BASE = "https://api.higgsfield.ai"
TEXTO_A_IMAGEN = "/higgsfield-ai/soul/v2/standard"
ESPERA_ENTRE_CONSULTAS = 3
INTENTOS_MAXIMOS = 100
TERMINALES_BUENOS = {"completed", "succeeded", "success", "done", "finished"}
TERMINALES_MALOS = {"failed", "error", "canceled", "cancelled", "rejected"}


class ErrorDeHiggsfield(RuntimeError):
    """La API rechazó el pedido o devolvió algo que no se entiende."""


def credenciales() -> str:
    entorno = {**os.environ, **leer_variables_del_entorno()}
    identificador = (entorno.get("HF_API_KEY_ID") or "").strip()
    secreto = (entorno.get("HF_API_KEY_SECRET") or "").strip()
    if not identificador or not secreto:
        raise SystemExit(
            "Faltan HF_API_KEY_ID y HF_API_KEY_SECRET en .env.local."
        )
    return f"Key {identificador}:{secreto}"


def pedir(ruta_o_url: str, cuerpo: dict | None = None) -> dict:
    """Una llamada a la API. Nunca imprime la credencial."""
    url = ruta_o_url if ruta_o_url.startswith("http") else BASE + ruta_o_url
    datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
    peticion = urllib.request.Request(
        url,
        data=datos,
        method="POST" if datos is not None else "GET",
        headers={
            "Authorization": credenciales(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(peticion, timeout=120) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detalle = error.read().decode("utf-8", "replace")[:400]
        raise ErrorDeHiggsfield(f"HTTP {error.code}: {detalle}") from error
    except urllib.error.URLError as error:
        raise ErrorDeHiggsfield(f"no se pudo llegar a la API: {error.reason}") from error


def buscar_urls(datos) -> list[str]:
    """Saca las URLs de archivo de una respuesta, sin asumir su forma.

    El contrato publicado no dice dónde aparece el resultado, y la forma
    cambia entre modelos. En vez de adivinar una ruta fija se recorre lo que
    vino: es feo, pero no se rompe cuando agregan un nivel.
    """
    encontradas: list[str] = []

    def recorrer(nodo):
        if isinstance(nodo, dict):
            for clave, valor in nodo.items():
                if isinstance(valor, str) and valor.startswith("http") and (
                    clave in {"url", "raw_url", "min_url", "output_url", "result_url"}
                    or any(valor.lower().split("?")[0].endswith(ext)
                           for ext in (".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm"))
                ):
                    encontradas.append(valor)
                else:
                    recorrer(valor)
        elif isinstance(nodo, list):
            for elemento in nodo:
                recorrer(elemento)

    recorrer(datos)
    return list(dict.fromkeys(encontradas))


def esperar(estado_url: str, crudo: bool) -> dict:
    for intento in range(INTENTOS_MAXIMOS):
        datos = pedir(estado_url)
        estado = str(datos.get("status") or datos.get("state") or "").lower()

        if crudo:
            print(json.dumps(datos, indent=2, ensure_ascii=False)[:1500])

        if estado in TERMINALES_BUENOS or (not estado and buscar_urls(datos)):
            return datos
        if estado in TERMINALES_MALOS:
            raise ErrorDeHiggsfield(
                f"la generación terminó en «{estado}»: "
                f"{json.dumps(datos, ensure_ascii=False)[:300]}"
            )

        print(f"  {estado or 'en curso'}… ({intento + 1})", end="\r", flush=True)
        time.sleep(ESPERA_ENTRE_CONSULTAS)

    raise ErrorDeHiggsfield("la generación no terminó a tiempo")


def bajar(url: str, destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=300) as respuesta:
        destino.write_bytes(respuesta.read())
    return destino


def main() -> None:
    analizador = argparse.ArgumentParser(
        description="Genera contenido visual con Higgsfield y lo baja a disco."
    )
    analizador.add_argument("prompt", help="qué querés que genere")
    analizador.add_argument("--salida", default="contenido",
                            help="carpeta donde dejar los archivos")
    analizador.add_argument("--crudo", action="store_true",
                            help="imprime la respuesta de la API tal cual")
    argumentos = analizador.parse_args()

    print(f"Pidiendo: {argumentos.prompt!r}")
    encolado = pedir(TEXTO_A_IMAGEN, {"prompt": argumentos.prompt})

    if argumentos.crudo:
        print(json.dumps(encolado, indent=2, ensure_ascii=False)[:1500])

    estado_url = encolado.get("status_url") or encolado.get("statusUrl")
    if not estado_url:
        raise SystemExit(
            "La API no devolvió status_url. Respuesta: "
            + json.dumps(encolado, ensure_ascii=False)[:400]
        )

    print(f"  encolado ({encolado.get('request_id', 'sin id')})")
    final = esperar(estado_url, argumentos.crudo)

    urls = buscar_urls(final)
    if not urls:
        raise SystemExit(
            "Terminó pero no encontré el archivo. Corré con --crudo para ver "
            "la forma de la respuesta:\n"
            + json.dumps(final, ensure_ascii=False)[:600]
        )

    sello = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    carpeta = Path(argumentos.salida)
    print()
    for numero, url in enumerate(urls, start=1):
        extension = Path(url.split("?")[0]).suffix or ".png"
        nombre = f"{sello}-{numero}{extension}" if len(urls) > 1 else f"{sello}{extension}"
        ruta = bajar(url, carpeta / nombre)
        print(f"  {ruta}  ({ruta.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
