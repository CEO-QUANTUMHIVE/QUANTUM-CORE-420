"""Aplica la migración de Fase 5a (promoción de resumen y registro) en el entorno remoto.

Mismo patrón que aplicar_migracion_fase_5a.py: lee .env.local, abre una
conexión directa a Postgres y ejecuta la migración dentro de una transacción.
"""

from __future__ import annotations

from pathlib import Path
import sys

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion

MIGRACION = REPO / "supabase" / "migrations" / "20260811090000_fase_5a_promocion_y_registro.sql"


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
    print("Funciones nuevas: registrar_resumen_promovido (quantumcore y api_quantumcore)")
    print("Vista nueva: api_quantumcore.departamentos_conectados")


if __name__ == "__main__":
    main()
