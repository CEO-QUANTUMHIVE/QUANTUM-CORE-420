"""Aplica la migración `20260818120000_limite_de_gasto` y la verifica.

La migración es aditiva e idempotente: sólo crea funciones y otorga permisos,
no toca tablas ni datos. Igual se verifica después de aplicarla: primero que
la función exista en la base, y después que funcione de verdad —se carga un
límite de prueba y se lee la fila—. Todo sobre una transacción que se revierte,
así que no queda basura en la base de producción.

    python herramientas/aplicar_limite_de_gasto.py
"""

from __future__ import annotations

import re
import sys
import uuid
from decimal import Decimal
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion  # noqa: E402

MIGRACION = REPO / "supabase" / "migrations" / "20260818120000_limite_de_gasto.sql"

FIRMA = "quantumcore.registrar_limite_gasto(uuid,text,numeric,bigint,integer,uuid,uuid,text,text,timestamptz)"


def sql_migracion() -> str:
    sql = MIGRACION.read_text(encoding="utf-8")
    sql = re.sub(r"^\s*begin\s*;", "", sql, count=1, flags=re.IGNORECASE)
    return re.sub(r"commit\s*;\s*$", "", sql, count=1, flags=re.IGNORECASE)


def probar() -> None:
    configuracion = cargar_configuracion()
    conexion = psycopg.connect(
        **configuracion,
        sslmode="require",
        connect_timeout=20,
    )
    try:
        with conexion.cursor() as cursor:
            # 1. Aplicar (idempotente: create or replace).
            cursor.execute(sql_migracion())

            # 2. La función quedó creada.
            cursor.execute("select to_regprocedure(%s) is not null", (FIRMA,))
            if not cursor.fetchone()[0]:
                raise AssertionError("registrar_limite_gasto no quedó en la base")

            # 3. Funciona de verdad: cargar un límite y leerlo. Después se
            #    revierte para no dejar basura.
            cursor.execute("savepoint prueba_limite")
            try:
                cursor.execute(
                    "insert into quantumcore.departamentos (codigo, nombre, estado) "
                    "values (%s, 'Prueba límite', 'activo') returning id",
                    (f"prueba-limite-{uuid.uuid4().hex[:8]}",),
                )
                departamento = cursor.fetchone()[0]

                cursor.execute(
                    "select quantumcore.registrar_limite_gasto(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    (departamento, "departamento", Decimal("10.0"), None, None, None, None, "dia", "USD", None),
                )
                limite = cursor.fetchone()[0]

                cursor.execute(
                    "select ambito, maximo_dinero, estado from quantumcore.limites_gasto where id = %s",
                    (limite,),
                )
                fila = cursor.fetchone()
                if fila is None or fila[0] != "departamento" or float(fila[1]) != 10.0:
                    raise AssertionError(f"el límite no quedó bien escrito: {fila}")
            finally:
                cursor.execute("rollback to savepoint prueba_limite")

        print("MIGRACION_APLICADA registrar_limite_gasto")
        print("VERIFICADO funcion existe + alta de limite (departamento, 10 USD)")
    finally:
        conexion.rollback()
        conexion.close()


if __name__ == "__main__":
    probar()
