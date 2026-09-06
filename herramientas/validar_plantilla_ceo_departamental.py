"""Valida la plantilla SQL en Postgres y revierte toda la transacción."""

from __future__ import annotations

from pathlib import Path
import sys

import psycopg

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from herramientas.validar_fase_2_remota import cargar_configuracion


PLANTILLA = RAIZ / "plantillas" / "ceo_departamental" / "plano_control_departamental.sql"


def main() -> None:
    sql = PLANTILLA.read_text(encoding="utf-8")
    conexion = psycopg.connect(**cargar_configuracion())
    try:
        with conexion.cursor() as cursor:
            cursor.execute(
                "select exists(select 1 from information_schema.schemata "
                "where schema_name = 'quantumdepartamento')"
            )
            if cursor.fetchone()[0]:
                raise SystemExit(
                    "El esquema quantumdepartamento ya existe; la validación no lo toca."
                )
            cursor.execute(sql)
            cursor.execute(
                "select count(*) from information_schema.tables "
                "where table_schema = 'quantumdepartamento'"
            )
            tablas = cursor.fetchone()[0]
            cursor.execute(
                "select count(*) from information_schema.routines "
                "where routine_schema = 'quantumdepartamento'"
            )
            funciones = cursor.fetchone()[0]
    finally:
        conexion.rollback()
        conexion.close()

    print(
        f"Plantilla SQL válida en transacción: {tablas} tablas, "
        f"{funciones} funciones; ROLLBACK confirmado."
    )


if __name__ == "__main__":
    main()
