"""Certifica el catálogo vivo de Alibaba sin cargar contexto de proyecto.

La herramienta consulta ``/models`` y prueba cada identificador contra
``/chat/completions`` con un mensaje de un carácter y una salida máxima de un
token. Los modelos especializados quedan clasificados por la respuesta del
servicio; nunca se imprime ni se guarda la credencial.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


def normalizar_base_url(valor: str) -> str:
    url = valor.strip().strip('"').strip("'").rstrip("/")
    partes = urlparse(url)
    if partes.scheme != "https" or not partes.hostname:
        raise ValueError("DASHSCOPE_URL no es una URL HTTPS válida")
    return url


def region_del_endpoint(base_url: str) -> str:
    host = urlparse(base_url).hostname or ""
    for region in ("ap-southeast-1", "cn-beijing", "us-east-1", "cn-hongkong"):
        if region in host:
            return region
    return "desconocida"


def cargar_clave(ruta: Path) -> str:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    clave = str(datos.get("alibaba", {}).get("key", "")).strip()
    if not clave:
        raise ValueError("No hay una credencial Alibaba en el almacén indicado")
    return clave


def leer_variable_entorno(ruta: Path, nombre: str) -> str:
    if not ruta.exists():
        return ""
    encontrados: list[str] = []
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        limpia = linea.strip()
        if not limpia.startswith(f"{nombre}="):
            continue
        valor = limpia.split("=", 1)[1]
        partes = shlex.split(valor, comments=True)
        if partes:
            encontrados.append(partes[0])
    return encontrados[-1] if encontrados else ""


def pedir_json(
    url: str,
    clave: str,
    *,
    cuerpo: dict[str, object] | None = None,
    segundos: float,
) -> tuple[int, dict[str, object]]:
    encabezados = {"Authorization": f"Bearer {clave}"}
    datos = None
    metodo = "GET"
    if cuerpo is not None:
        metodo = "POST"
        encabezados["Content-Type"] = "application/json"
        datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
    pedido = urllib.request.Request(
        url,
        data=datos,
        headers=encabezados,
        method=metodo,
    )
    try:
        with urllib.request.urlopen(pedido, timeout=segundos) as respuesta:
            bruto = respuesta.read().decode("utf-8", errors="replace")
            return respuesta.status, json.loads(bruto) if bruto else {}
    except urllib.error.HTTPError as error:
        bruto = error.read().decode("utf-8", errors="replace")
        try:
            detalle = json.loads(bruto) if bruto else {}
        except json.JSONDecodeError:
            detalle = {"message": bruto[:300]}
        return error.code, detalle


def detalle_error(datos: dict[str, object]) -> str:
    error = datos.get("error")
    if isinstance(error, dict):
        mensaje = error.get("message") or error.get("code")
    else:
        mensaje = error
    mensaje = mensaje or datos.get("message") or datos.get("code") or "sin detalle"
    return str(mensaje).replace("\n", " ")[:240]


def clasificar_estado(codigo: int, detalle: str) -> str:
    texto = detalle.lower()
    if 200 <= codigo < 300:
        return "listo_chat"
    if codigo == 429:
        return "cuota"
    if "product is not activated" in texto:
        return "sin_acceso"
    if codigo in {401, 403}:
        return "sin_acceso"
    if codigo == 404:
        return "no_disponible"
    if codigo == 400 and any(
        pista in texto
        for pista in (
            "not support",
            "unsupported",
            "modality",
            "audio",
            "image",
            "embedding",
            "realtime",
            "only support",
            "voice property is required",
            "field required: input.text",
            "url error",
            "content parameter's length invalid",
        )
    ):
        return "no_chat"
    if "internal error" in texto or "internalerror" in texto:
        return "degradado"
    return "error"


def probar_modelo(base_url: str, clave: str, modelo: str, segundos: float) -> dict[str, object]:
    inicio = time.monotonic()
    try:
        def llamar(contenido: object, max_tokens: int) -> tuple[int, dict[str, object]]:
            return pedir_json(
                f"{base_url}/chat/completions",
                clave,
                cuerpo={
                    "model": modelo,
                    "messages": [{"role": "user", "content": contenido}],
                    "max_tokens": max_tokens,
                    "stream": False,
                },
                segundos=segundos,
            )

        codigo, datos = llamar("OK", 1)
        detalle_inicial = detalle_error(datos) if codigo >= 300 else ""
        if codigo == 400 and "max_tokens" in detalle_inicial.lower():
            codigo, datos = llamar("OK", 10)
        elif codigo == 400 and any(
            pista in detalle_inicial.lower()
            for pista in ("valid list", "invalid message type")
        ):
            codigo, datos = llamar([{"type": "text", "text": "OK"}], 10)
        detalle = "respuesta válida" if 200 <= codigo < 300 else detalle_error(datos)
        return {
            "modelo": modelo,
            "estado": clasificar_estado(codigo, detalle),
            "http": codigo,
            "latencia_ms": int((time.monotonic() - inicio) * 1000),
            "detalle": detalle,
        }
    except TimeoutError:
        estado, detalle = "timeout", "tiempo máximo agotado"
    except urllib.error.URLError as error:
        estado, detalle = "error_red", str(error.reason)[:240]
    except Exception as error:  # noqa: BLE001 - una sonda debe registrar y seguir
        estado, detalle = "error", str(error).replace("\n", " ")[:240]
    return {
        "modelo": modelo,
        "estado": estado,
        "http": None,
        "latencia_ms": int((time.monotonic() - inicio) * 1000),
        "detalle": detalle,
    }


def ejecutar(args: argparse.Namespace) -> int:
    base_url = normalizar_base_url(
        args.url
        or os.environ.get("DASHSCOPE_URL", "")
        or leer_variable_entorno(args.archivo_entorno, "DASHSCOPE_URL")
    )
    clave = cargar_clave(args.auth_json)
    codigo, catalogo = pedir_json(
        f"{base_url}/models",
        clave,
        segundos=args.segundos,
    )
    if codigo != 200:
        raise RuntimeError(f"Alibaba devolvió HTTP {codigo}: {detalle_error(catalogo)}")
    modelos = sorted(
        str(item["id"])
        for item in catalogo.get("data", [])
        if isinstance(item, dict) and item.get("id")
    )
    print(f"Catálogo vivo: {len(modelos)} modelos. Sondas paralelas: {args.concurrencia}")

    anteriores: dict[str, dict[str, object]] = {}
    if args.continuar and args.continuar.exists():
        previo = json.loads(args.continuar.read_text(encoding="utf-8"))
        anteriores = {
            str(item["modelo"]): item
            for item in previo.get("resultados", [])
            if isinstance(item, dict)
            and item.get("modelo")
            and item.get("estado") == "listo_chat"
        }
    a_probar = [modelo for modelo in modelos if modelo not in anteriores]
    resultados: list[dict[str, object]] = list(anteriores.values())
    if anteriores:
        print(
            f"Se conservan {len(anteriores)} certificados; "
            f"se reintentan {len(a_probar)}."
        )
    with ThreadPoolExecutor(max_workers=args.concurrencia) as ejecutor:
        pendientes = {
            ejecutor.submit(probar_modelo, base_url, clave, modelo, args.segundos): modelo
            for modelo in a_probar
        }
        for futuro in as_completed(pendientes):
            resultado = futuro.result()
            resultados.append(resultado)
            print(
                f"{resultado['estado']:<14} {resultado['latencia_ms']:>6} ms  "
                f"{resultado['modelo']}"
            )

    resultados.sort(key=lambda item: str(item["modelo"]))
    resumen: dict[str, int] = {}
    for resultado in resultados:
        estado = str(resultado["estado"])
        resumen[estado] = resumen.get(estado, 0) + 1
    salida = {
        "proveedor": "alibaba",
        "verificado_en": datetime.now(timezone.utc).isoformat(),
        "region": region_del_endpoint(base_url),
        "total_catalogo": len(modelos),
        "resumen": resumen,
        "resultados": resultados,
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(
        json.dumps(salida, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Resultado guardado en {args.salida}")
    print("Resumen: " + ", ".join(f"{k}={v}" for k, v in sorted(resumen.items())))
    return 0


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", help="Base URL HTTPS del workspace Alibaba")
    parser.add_argument(
        "--archivo-entorno",
        type=Path,
        default=Path.cwd() / ".env.local",
    )
    parser.add_argument(
        "--auth-json",
        type=Path,
        default=Path.home() / ".local/share/opencode/auth.json",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=Path.home()
        / ".local/share/quantumcore/certificaciones/alibaba.json",
    )
    parser.add_argument(
        "--continuar",
        type=Path,
        help="Inventario previo: conserva los modelos ya certificados",
    )
    parser.add_argument("--concurrencia", type=int, default=6)
    parser.add_argument("--segundos", type=float, default=30.0)
    args = parser.parse_args()
    if not 1 <= args.concurrencia <= 16:
        parser.error("--concurrencia debe estar entre 1 y 16")
    return args


if __name__ == "__main__":
    raise SystemExit(ejecutar(argumentos()))
