"""Aplica una migración de `supabase/migrations/` en el entorno remoto.

Reemplaza a los `aplicar_migracion_fase_*.py`, que eran el mismo archivo
copiado con otro nombre de migración adentro.

    python herramientas/aplicar_migracion.py 20260815030000_dominus_delega_desde_el_chat

El nombre puede ir con o sin `.sql`. La migración corre entera dentro de una
transacción: si algo falla, no queda a medias.

Con --retroceso aplica el archivo de `supabase/retrocesos/` en vez del de
`migrations/`, que es lo que hay que poder hacer para deshacer.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion  # noqa: E402


def ubicar(nombre: str, retroceso: bool) -> Path:
    carpeta = REPO / "supabase" / ("retrocesos" if retroceso else "migrations")
    base = nombre[:-4] if nombre.endswith(".sql") else nombre
    if retroceso and not base.endswith("_down"):
        base += "_down"
    archivo = carpeta / f"{base}.sql"
    if not archivo.exists():
        disponibles = "\n  ".join(sorted(p.stem for p in carpeta.glob("*.sql")))
        raise SystemExit(f"No existe {archivo}.\nHay:\n  {disponibles}")
    return archivo


def main() -> None:
    analizador = argparse.ArgumentParser(description="Aplica una migración en el entorno remoto.")
    analizador.add_argument("nombre", help="nombre del archivo, con o sin .sql")
    analizador.add_argument("--retroceso", action="store_true",
                            help="aplica el retroceso en vez de la migración")
    argumentos = analizador.parse_args()

    archivo = ubicar(argumentos.nombre, argumentos.retroceso)
    sql = archivo.read_text(encoding="utf-8")

    print(f"Aplicando {'retroceso' if argumentos.retroceso else 'migración'}: {archivo.name}")
    with psycopg.connect(**cargar_configuracion(), autocommit=False) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(sql)
        conexion.commit()
    print("Listo.")


if __name__ == "__main__":
    main()
