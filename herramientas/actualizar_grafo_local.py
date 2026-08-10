#!/usr/bin/env python3
"""Reconstruye las capas estructural y semántica del grafo sin usar APIs."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from generar_grafo_semantico_local import ejecutar as generar_semantica


def preparar_reconstruccion_limpia(raiz: Path) -> str | None:
    """Deja sólo la capa semántica local mientras Graphify reconstruye el AST."""
    ruta = raiz / "graphify-out" / "graph.json"
    if not ruta.exists():
        return None
    original = ruta.read_text(encoding="utf-8")
    grafo = json.loads(original)
    nodos = [
        nodo for nodo in grafo.get("nodes", [])
        if nodo.get("_origin") == "semantico_local"
    ]
    enlaces = [
        enlace for enlace in grafo.get("links", [])
        if enlace.get("_origin") == "semantico_local"
    ]
    semilla = {
        "nodes": nodos,
        "hyperedges": [],
        "input_tokens": 0,
        "output_tokens": 0,
        "links": enlaces,
    }
    ruta.write_text(
        json.dumps(semilla, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return original


def ejecutar_comando(comando: list[str], raiz: Path) -> None:
    resultado = subprocess.run(comando, cwd=raiz, check=False)
    if resultado.returncode != 0:
        raise SystemExit(
            f"Falló el comando local ({resultado.returncode}): {' '.join(comando)}"
        )


def actualizar(raiz: Path, solo_semantico: bool = False) -> None:
    raiz = raiz.resolve()
    ruta_grafo = raiz / "graphify-out" / "graph.json"
    original = None
    try:
        if not solo_semantico:
            ejecutable = shutil.which("graphify")
            if not ejecutable:
                raise SystemExit(
                    "Graphify no está instalado. Ejecutá: python -m pip install -r "
                    "herramientas/requirements.txt"
                )
            original = preparar_reconstruccion_limpia(raiz)
            ejecutar_comando(
                [ejecutable, "update", ".", "--force", "--no-cluster"],
                raiz,
            )

        semantico = generar_semantica(raiz, mezclar=True)

        if not solo_semantico:
            ejecutable = shutil.which("graphify")
            if ejecutable:
                ejecutar_comando([ejecutable, "export", "html"], raiz)
    except BaseException:
        if original is not None:
            ruta_grafo.write_text(original, encoding="utf-8")
        raise

    print(
        "Grafo actualizado localmente: "
        f"{len(semantico['nodes'])} nodos semánticos, "
        f"{len(semantico['edges'])} relaciones, costo API 0"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raiz",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="raíz del repositorio",
    )
    parser.add_argument(
        "--solo-semantico",
        action="store_true",
        help="omite la reconstrucción estructural de Graphify",
    )
    argumentos = parser.parse_args()
    actualizar(argumentos.raiz, argumentos.solo_semantico)


if __name__ == "__main__":
    main()
