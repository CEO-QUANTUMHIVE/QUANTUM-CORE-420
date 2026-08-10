#!/usr/bin/env python3
"""Reconstruye las capas estructural y semántica del grafo sin usar APIs."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from generar_grafo_semantico_local import ejecutar as generar_semantica


def ejecutar_comando(comando: list[str], raiz: Path) -> None:
    resultado = subprocess.run(comando, cwd=raiz, check=False)
    if resultado.returncode != 0:
        raise SystemExit(
            f"Falló el comando local ({resultado.returncode}): {' '.join(comando)}"
        )


def actualizar(raiz: Path, solo_semantico: bool = False) -> None:
    raiz = raiz.resolve()
    if not solo_semantico:
        ejecutable = shutil.which("graphify")
        if not ejecutable:
            raise SystemExit(
                "Graphify no está instalado. Ejecutá: python -m pip install -r "
                "herramientas/requirements.txt"
            )
        ejecutar_comando(
            [ejecutable, "update", ".", "--force", "--no-cluster"],
            raiz,
        )

    semantico = generar_semantica(raiz, mezclar=True)

    if not solo_semantico:
        ejecutable = shutil.which("graphify")
        if ejecutable:
            ejecutar_comando([ejecutable, "export", "html"], raiz)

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
