#!/usr/bin/env python3
"""Genera y mezcla un grafo semántico local sin usar servicios externos."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path


VERSION_EXTRACTOR = "1.0.0"
# `.data` y `.cloudflare` guardan datos de ejecución de las apps (catálogos
# de usuarios, estado local de Workers): nunca entran al grafo.
CARPETAS_EXCLUIDAS = {
    ".cloudflare",
    ".data",
    ".git",
    ".vinext",
    ".next",
    ".wrangler",
    ".superpowers",
    "dist",
    "graphify-out",
    "node_modules",
}

CONCEPTOS_BASE = (
    "QuantumCore",
    "QuantumHive",
    "Dominus",
    "Sergio",
    "CEO departamental",
    "departamento",
    "memoria global",
    "memoria departamental",
    "bus de eventos",
    "bandeja de salida",
    "bandeja de entrada",
    "metagrafo",
    "Graphify",
    "Supabase",
    "Postgres",
    "pgvector",
    "Cloud Run",
    "Cloud Scheduler",
    "GitHub App",
    "NodoQuantum",
    "ProcesadorDeFondo",
    "AdaptadorDeDepartamento",
    "ConstructorDeContexto",
    "ServicioOrquestador",
    "ServicioDeMemoria",
    "ServicioDeTrabajos",
    "ServicioDeEventos",
    "identidad",
    "permisos",
    "RLS",
    "auditoría",
    "idempotencia",
    "trazabilidad",
    "Fase 1",
    "Fase 2",
    "Fase 3",
    "Fase 4",
    "Fase 5a",
    "Fase 5b",
    "Fase 6",
    "Fase 7",
    "Fase 8",
)

PATRON_ENCABEZADO = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
PATRON_CODIGO = re.compile(r"`([^`\n]{2,100})`")
PATRON_NEGRITA = re.compile(r"\*\*([^*\n]{2,100})\*\*")
PATRON_ENLACE = re.compile(r"\[[^\]]+\]\(([^)]+\.md)(?:#[^)]+)?\)", re.IGNORECASE)
PATRON_ALIAS_MERMAID = re.compile(r'^\s*([A-Za-z][A-Za-z0-9_]*)\s*\[+\"?([^\]"\n]+)')
PATRON_FLECHA_MERMAID = re.compile(
    r'^\s*([A-Za-z][A-Za-z0-9_]*)(?:\s*\[+"?([^\]"\n]+)"?\]+)?\s*'
    r"(?:-->|---|<-->|<--|-\.->|==>)(?:\|[^|]+\|)?\s*"
    r'([A-Za-z][A-Za-z0-9_]*)(?:\s*\[+"?([^\]"\n]+)"?\]+)?'
)


def identificador(prefijo: str, valor: str) -> str:
    resumen = hashlib.sha256(valor.encode("utf-8")).hexdigest()[:20]
    return f"sem_{prefijo}_{resumen}"


def limpiar_etiqueta(valor: str) -> str:
    return re.sub(r"\s+", " ", valor.strip().strip("`*_#|:;,.()[]{}"))


def clave_texto(valor: str) -> str:
    normalizado = unicodedata.normalize("NFKD", valor).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", normalizado.casefold()).strip()


def es_concepto_util(valor: str) -> bool:
    if not 2 <= len(valor) <= 100:
        return False
    if valor.startswith(("http://", "https://", "./", "../")):
        return False
    if "/" in valor or "\\" in valor:
        return False
    if valor.casefold() in {"texto", "estado", "trabajo", "tabla", "fase", "valor", "true", "false"}:
        return False
    return bool(re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", valor))


def archivos_markdown(raiz: Path) -> list[Path]:
    archivos = []
    for ruta in raiz.rglob("*.md"):
        if any(parte in CARPETAS_EXCLUIDAS for parte in ruta.relative_to(raiz).parts):
            continue
        archivos.append(ruta)
    return sorted(archivos, key=lambda ruta: ruta.as_posix().casefold())


def dividir_secciones(texto: str) -> list[dict]:
    lineas = texto.splitlines()
    secciones: list[dict] = []
    actual = {"titulo": "Documento", "nivel": 0, "linea": 1, "lineas": []}
    for numero, linea in enumerate(lineas, start=1):
        coincidencia = PATRON_ENCABEZADO.match(linea)
        if coincidencia:
            if actual["lineas"] or actual["titulo"] != "Documento":
                secciones.append(actual)
            actual = {
                "titulo": limpiar_etiqueta(coincidencia.group(2)),
                "nivel": len(coincidencia.group(1)),
                "linea": numero,
                "lineas": [],
            }
        else:
            actual["lineas"].append(linea)
    if actual["lineas"] or actual["titulo"] != "Documento":
        secciones.append(actual)
    return secciones


class ConstructorGrafo:
    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz
        self.nodos: dict[str, dict] = {}
        self.aristas: dict[tuple[str, str, str, str], dict] = {}
        self.conceptos_por_clave: dict[str, str] = {}

    def agregar_nodo(self, nodo: dict) -> str:
        self.nodos.setdefault(nodo["id"], nodo)
        return nodo["id"]

    def agregar_concepto(self, etiqueta: str, fuente: str, linea: int) -> str | None:
        etiqueta = limpiar_etiqueta(etiqueta)
        if not es_concepto_util(etiqueta):
            return None
        clave = clave_texto(etiqueta)
        existente = self.conceptos_por_clave.get(clave)
        if existente:
            return existente
        nodo_id = identificador("concepto", clave)
        self.conceptos_por_clave[clave] = nodo_id
        return self.agregar_nodo(
            {
                "id": nodo_id,
                "label": etiqueta,
                "file_type": "concepto",
                "source_file": fuente,
                "source_location": f"L{linea}",
                "_origin": "semantico_local",
                "extractor_version": VERSION_EXTRACTOR,
            }
        )

    def agregar_arista(
        self,
        origen: str,
        destino: str,
        relacion: str,
        confianza: str,
        fuente: str,
        linea: int,
        contexto: str,
        peso: float = 1.0,
    ) -> None:
        if not origen or not destino or origen == destino:
            return
        clave = (origen, destino, relacion, fuente)
        if clave in self.aristas:
            self.aristas[clave]["weight"] = round(self.aristas[clave]["weight"] + peso, 3)
            return
        self.aristas[clave] = {
            "source": origen,
            "target": destino,
            "relation": relacion,
            "context": contexto[:300],
            "confidence": confianza,
            "source_file": fuente,
            "source_location": f"L{linea}",
            "weight": peso,
            "_origin": "semantico_local",
        }

    def conceptos_en_texto(self, texto: str, fuente: str, linea: int) -> list[str]:
        encontrados: list[str] = []
        texto_clave = clave_texto(texto)
        for concepto in CONCEPTOS_BASE:
            if clave_texto(concepto) in texto_clave:
                nodo = self.agregar_concepto(concepto, fuente, linea)
                if nodo:
                    encontrados.append(nodo)
        for patron in (PATRON_CODIGO, PATRON_NEGRITA):
            for coincidencia in patron.findall(texto):
                nodo = self.agregar_concepto(coincidencia, fuente, linea)
                if nodo:
                    encontrados.append(nodo)
        return list(dict.fromkeys(encontrados))

    def procesar_mermaid(self, lineas: list[str], fuente: str, linea_base: int) -> None:
        alias: dict[str, str] = {}
        for desplazamiento, linea in enumerate(lineas):
            coincidencia = PATRON_ALIAS_MERMAID.match(linea)
            if coincidencia:
                alias[coincidencia.group(1)] = limpiar_etiqueta(coincidencia.group(2))
            flecha = PATRON_FLECHA_MERMAID.match(linea)
            if not flecha:
                continue
            origen_etiqueta = flecha.group(2) or alias.get(flecha.group(1), flecha.group(1))
            destino_etiqueta = flecha.group(4) or alias.get(flecha.group(3), flecha.group(3))
            origen = self.agregar_concepto(origen_etiqueta, fuente, linea_base + desplazamiento)
            destino = self.agregar_concepto(destino_etiqueta, fuente, linea_base + desplazamiento)
            self.agregar_arista(
                origen or "",
                destino or "",
                "se_relaciona_con",
                "EXTRACTED",
                fuente,
                linea_base + desplazamiento,
                limpiar_etiqueta(linea),
            )

    def procesar_documento(self, ruta: Path) -> None:
        relativa = ruta.relative_to(self.raiz).as_posix()
        texto = ruta.read_text(encoding="utf-8")
        documento_id = identificador("documento", relativa.casefold())
        self.agregar_nodo(
            {
                "id": documento_id,
                "label": relativa,
                "file_type": "documento",
                "source_file": relativa,
                "source_location": "L1",
                "_origin": "semantico_local",
                "extractor_version": VERSION_EXTRACTOR,
            }
        )

        for destino_relativo in PATRON_ENLACE.findall(texto):
            destino = (ruta.parent / destino_relativo).resolve()
            try:
                destino_repo = destino.relative_to(self.raiz.resolve()).as_posix()
            except ValueError:
                continue
            if destino.exists():
                destino_id = identificador("documento", destino_repo.casefold())
                self.agregar_nodo(
                    {
                        "id": destino_id,
                        "label": destino_repo,
                        "file_type": "documento",
                        "source_file": destino_repo,
                        "source_location": "L1",
                        "_origin": "semantico_local",
                        "extractor_version": VERSION_EXTRACTOR,
                    }
                )
                self.agregar_arista(
                    documento_id,
                    destino_id,
                    "referencia",
                    "EXTRACTED",
                    relativa,
                    1,
                    destino_relativo,
                )

        for seccion in dividir_secciones(texto):
            seccion_id = identificador(
                "seccion",
                f"{relativa.casefold()}#{seccion['linea']}#{clave_texto(seccion['titulo'])}",
            )
            self.agregar_nodo(
                {
                    "id": seccion_id,
                    "label": seccion["titulo"],
                    "file_type": "seccion",
                    "source_file": relativa,
                    "source_location": f"L{seccion['linea']}",
                    "nivel": seccion["nivel"],
                    "_origin": "semantico_local",
                    "extractor_version": VERSION_EXTRACTOR,
                }
            )
            self.agregar_arista(
                documento_id,
                seccion_id,
                "contiene",
                "EXTRACTED",
                relativa,
                seccion["linea"],
                seccion["titulo"],
            )

            cuerpo = "\n".join(seccion["lineas"])
            conceptos = self.conceptos_en_texto(
                f"{seccion['titulo']}\n{cuerpo}", relativa, seccion["linea"]
            )
            for concepto_id in conceptos:
                relacion = "define" if "glosario" in clave_texto(seccion["titulo"]) else "menciona"
                self.agregar_arista(
                    seccion_id,
                    concepto_id,
                    relacion,
                    "EXTRACTED",
                    relativa,
                    seccion["linea"],
                    seccion["titulo"],
                )

            # Una muestra pequeña conserva relaciones útiles sin convertir el grafo
            # en una maraña cuadrática de coincidencias débiles.
            for origen, destino in itertools.combinations(sorted(conceptos)[:6], 2):
                self.agregar_arista(
                    origen,
                    destino,
                    "coaparece_con",
                    "INFERRED",
                    relativa,
                    seccion["linea"],
                    seccion["titulo"],
                    peso=0.25,
                )

            self.procesar_mermaid(seccion["lineas"], relativa, seccion["linea"] + 1)

    def construir(self) -> dict:
        for ruta in archivos_markdown(self.raiz):
            self.procesar_documento(ruta)
        return {
            "nodes": sorted(self.nodos.values(), key=lambda nodo: nodo["id"]),
            "edges": sorted(
                self.aristas.values(),
                key=lambda arista: (
                    arista["source"],
                    arista["target"],
                    arista["relation"],
                    arista["source_file"],
                ),
            ),
            "hyperedges": [],
            "input_tokens": 0,
            "output_tokens": 0,
            "motor": "python_local_sin_api",
            "extractor_version": VERSION_EXTRACTOR,
        }


def mezclar_con_graphify(raiz: Path, semantico: dict) -> dict:
    ruta_grafo = raiz / "graphify-out" / "graph.json"
    if ruta_grafo.exists():
        grafo = json.loads(ruta_grafo.read_text(encoding="utf-8"))
    else:
        grafo = {"nodes": [], "links": [], "hyperedges": [], "input_tokens": 0, "output_tokens": 0}

    nodos_estructurales = [
        nodo for nodo in grafo.get("nodes", []) if nodo.get("_origin") != "semantico_local"
    ]
    enlaces_estructurales = [
        enlace for enlace in grafo.get("links", []) if enlace.get("_origin") != "semantico_local"
    ]

    def unicos_exactos(elementos: list[dict]) -> list[dict]:
        vistos: set[str] = set()
        resultado: list[dict] = []
        for elemento in elementos:
            clave = json.dumps(elemento, sort_keys=True, ensure_ascii=False)
            if clave in vistos:
                continue
            vistos.add(clave)
            resultado.append(elemento)
        return resultado

    nodos_estructurales = unicos_exactos(nodos_estructurales)
    enlaces_estructurales = unicos_exactos(enlaces_estructurales)
    ids = {nodo["id"] for nodo in nodos_estructurales}
    nodos_semanticos = [nodo for nodo in semantico["nodes"] if nodo["id"] not in ids]

    grafo["nodes"] = nodos_estructurales + nodos_semanticos
    grafo["links"] = enlaces_estructurales + semantico["edges"]
    grafo["input_tokens"] = 0
    grafo["output_tokens"] = 0
    grafo["extraccion_semantica_local"] = {
        "motor": "python_local_sin_api",
        "version": VERSION_EXTRACTOR,
        "nodos": len(semantico["nodes"]),
        "relaciones": len(semantico["edges"]),
    }
    ruta_grafo.parent.mkdir(parents=True, exist_ok=True)
    ruta_grafo.write_text(
        json.dumps(grafo, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return grafo


def escribir_reporte(raiz: Path, semantico: dict, total_grafo: dict | None) -> None:
    carpeta = raiz / "graphify-out"
    carpeta.mkdir(parents=True, exist_ok=True)
    reporte = [
        "# Grafo semántico local",
        "",
        "Generado con Python local, sin API, sin claves y con costo externo cero.",
        "",
        f"- documentos procesados: {len(archivos_markdown(raiz))}",
        f"- nodos semánticos: {len(semantico['nodes'])}",
        f"- relaciones semánticas: {len(semantico['edges'])}",
        "- relaciones extraídas: documentos, secciones, referencias y Mermaid",
        "- relaciones inferidas: coaparición de conceptos dentro de una sección",
        "- costo de API: 0",
    ]
    if total_grafo is not None:
        reporte.extend(
            [
                f"- nodos totales combinados: {len(total_grafo.get('nodes', []))}",
                f"- relaciones totales combinadas: {len(total_grafo.get('links', []))}",
            ]
        )
    reporte.extend(
        [
            "",
            "Las relaciones `INFERRED` son hipótesis navegables, no hechos autorizantes.",
            "El contenido del grafo nunca modifica permisos ni ejecuta instrucciones.",
            "",
        ]
    )
    (carpeta / "GRAFO_SEMANTICO_LOCAL.md").write_text("\n".join(reporte), encoding="utf-8")


def ejecutar(raiz: Path, mezclar: bool = True) -> dict:
    raiz = raiz.resolve()
    semantico = ConstructorGrafo(raiz).construir()
    salida = raiz / "graphify-out" / "grafo-semantico-local.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(
        json.dumps(semantico, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    total = mezclar_con_graphify(raiz, semantico) if mezclar else None
    escribir_reporte(raiz, semantico, total)
    return semantico


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raiz",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="raíz del repositorio",
    )
    parser.add_argument(
        "--no-mezclar",
        action="store_true",
        help="genera la capa semántica sin modificar graphify-out/graph.json",
    )
    argumentos = parser.parse_args()
    resultado = ejecutar(argumentos.raiz, mezclar=not argumentos.no_mezclar)
    print(
        "Grafo semántico local: "
        f"{len(resultado['nodes'])} nodos, {len(resultado['edges'])} relaciones, costo API 0"
    )


if __name__ == "__main__":
    main()
