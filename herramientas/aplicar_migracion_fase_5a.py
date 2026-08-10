"""Aplica la migración de Fase 5a (Piloto Fábrica Web) en el entorno remoto.

Idéntico al patrón de aplicar_migracion_fase_4.py: lee .env.local,
abre una conexión directa a Postgres y ejecuta la migración.
"""

from __future__ import annotations

from pathlib import Path
import sys

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion

MIGRACION = REPO / "supabase" / "migrations" / "20260810160000_fase_5a_piloto_fabrica_web.sql"


def main() -> None:
    if not MIGRACION.exists():
        print(f"ERROR: migración no encontrada en {MIGRACION}")
        sys.exit(1)

    configuracion = cargar_configuracion()
    sql = MIGRACION.read_text(encoding="utf-8")

    print(f"Aplicando migración: {MIGRACION.name}")
    print("Conectando a Supabase...")

    with psycopg.connect(**configuracion, autocommit=False) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()

    print("Migración aplicada correctamente.")
    print("Tablas nuevas: dependencias_departamento, contratos, versiones_contrato, servicios, referencias_grafo")
    print("Funciones nuevas: crear_objetivo, delegar_a_ceo (quantumcore y api_quantumcore)")


if __name__ == "__main__":
    main()
