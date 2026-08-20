"""Aplica de verdad las migraciones pendientes a la base de producción.

A diferencia de los verificadores (`validar_memoria_evolutiva.py`), que
aplican y revierten para no dejar basura, este script aplica con commit
explícito y deja los cambios persistidos. Las migraciones son idempotentes.

    python herramientas/aplicar_migraciones.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion  # noqa: E402

MIGRACIONES = [
    "20260818120000_limite_de_gasto.sql",
    "20260819010000_memoria_mutable.sql",
    "20260819020000_actualizar_y_armar.sql",
    "20260819030000_revertir_y_borrar.sql",
    "20260819040000_origen_tipo_global.sql",
    "20260819050000_reflejo_automatico.sql",
    "20260820010000_trabajos_del_panel.sql",
]

FIRMAS = [
    "quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz)",
    "quantumcore.actualizar_resumen_departamento(uuid,uuid,text,text)",
    "quantumcore.armar_memoria_global(uuid,uuid)",
    "quantumcore.revertir_memoria(uuid,uuid)",
    "quantumcore.borrar_memoria_global(uuid,uuid)",
    "quantumcore.borrar_resumen_departamento(uuid,uuid)",
    "public.trabajos_del_panel()",
]


def sql_migracion(ruta: Path) -> str:
    sql = ruta.read_text(encoding="utf-8")
    sql = re.sub(r"^\s*begin\s*;", "", sql, count=1, flags=re.IGNORECASE)
    return re.sub(r"commit\s*;\s*$", "", sql, count=1, flags=re.IGNORECASE)


def aplicar() -> None:
    configuracion = cargar_configuracion()
    conexion = psycopg.connect(**configuracion, sslmode="require", connect_timeout=20)
    try:
        with conexion.cursor() as cursor:
            for nombre in MIGRACIONES:
                cursor.execute(sql_migracion(REPO / "supabase" / "migrations" / nombre))
            conexion.commit()
            for nombre in MIGRACIONES:
                print(f"aplicada {nombre}")

        # Verificación desde OTRA conexión, para confirmar que quedó confirmado.
        verificacion = psycopg.connect(**configuracion, sslmode="require", connect_timeout=20)
        try:
            with verificacion.cursor() as cursor:
                for firma in FIRMAS:
                    cursor.execute("select to_regprocedure(%s) is not null", (firma,))
                    if not cursor.fetchone()[0]:
                        raise AssertionError(f"no quedo en la base: {firma}")
                print(f"OK {len(FIRMAS)} funciones presentes")
                cursor.execute(
                    "select pg_get_constraintdef(oid) from pg_constraint "
                    "where conrelid='quantumcore.memorias_globales'::regclass "
                    "and conname='memorias_globales_origen_tipo_check'"
                )
                print("origen_tipo:", cursor.fetchone()[0])
        finally:
            verificacion.close()
    finally:
        conexion.close()

    print("MIGRACIONES_EN_PROD ok")


if __name__ == "__main__":
    aplicar()
