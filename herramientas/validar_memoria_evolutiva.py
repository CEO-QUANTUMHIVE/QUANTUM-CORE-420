"""Aplica y verifica las migraciones de memoria evolutiva contra la base.

Corre las migraciones (idempotentes) y después prueba de verdad, sobre una
transacción que se revierte al final para no dejar basura en producción:

  1. el reflejo automático: publicar un resumen promovido consolida la
     memoria general sola (sin llamar a armar_memoria_global);
  2. `actualizar_resumen_departamento` versiona y también se refleja;
  3. `revertir_memoria` restaura una versión archivada;
  4. el borrado selectivo: la autoridad puede, un no-autoridad recibe
     `solo_autoridad`.

    python herramientas/validar_memoria_evolutiva.py
"""

from __future__ import annotations

import re
import sys
import uuid
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion  # noqa: E402

MIGRACIONES = [
    REPO / "supabase" / "migrations" / "20260819010000_memoria_mutable.sql",
    REPO / "supabase" / "migrations" / "20260819020000_actualizar_y_armar.sql",
    REPO / "supabase" / "migrations" / "20260819030000_revertir_y_borrar.sql",
    REPO / "supabase" / "migrations" / "20260819040000_origen_tipo_global.sql",
    REPO / "supabase" / "migrations" / "20260819050000_reflejo_automatico.sql",
]


def sql_migracion(ruta: Path) -> str:
    sql = ruta.read_text(encoding="utf-8")
    sql = re.sub(r"^\s*begin\s*;", "", sql, count=1, flags=re.IGNORECASE)
    return re.sub(r"commit\s*;\s*$", "", sql, count=1, flags=re.IGNORECASE)


def probar() -> None:
    configuracion = cargar_configuracion()
    conexion = psycopg.connect(**configuracion, sslmode="require", connect_timeout=20)
    try:
        with conexion.cursor() as cursor:
            for ruta in MIGRACIONES:
                cursor.execute(sql_migracion(ruta))

            sufijo = uuid.uuid4().hex[:8]

            usuario_autoridad = uuid.uuid4()
            cursor.execute("insert into auth.users (id) values (%s)", (usuario_autoridad,))
            cursor.execute(
                "insert into quantumcore.configuracion_instancia (clave, nombre, usuario_autoridad_id) "
                "values ('principal', 'Principal', %s) "
                "on conflict (clave) do update set usuario_autoridad_id = excluded.usuario_autoridad_id",
                (usuario_autoridad,),
            )

            cursor.execute(
                "insert into quantumcore.departamentos (codigo, nombre, estado) values (%s, 'Prueba memoria', 'activo') returning id",
                (f"prueba-mem-{sufijo}",),
            )
            departamento = cursor.fetchone()[0]

            cursor.execute(
                "insert into quantumcore.repositorios (departamento_id, identificador_externo, url, estado) "
                "values (%s, %s, 'https://example.invalid', 'conectado') returning id",
                (departamento, f"repo-mem-{sufijo}"),
            )
            repositorio = cursor.fetchone()[0]

            cursor.execute(
                "insert into quantumcore.agentes (departamento_id, codigo, nombre, tipo, rol, estado) "
                "values (%s, %s, 'CEO prueba', 'servicio', 'ceo_departamental', 'activo') returning id",
                (departamento, f"ceo-mem-{sufijo}"),
            )
            ceo = cursor.fetchone()[0]

            cursor.execute(
                "insert into quantumcore.agentes (codigo, nombre, tipo, rol, estado) "
                "values (%s, 'Dominus prueba', 'agente_ia', 'administrador_global', 'activo') returning id",
                (f"dominus-mem-{sufijo}",),
            )
            dominus = cursor.fetchone()[0]

            # 1. Reflejo automático: insertar el resumen promovido consolida sola.
            cursor.execute(
                "insert into quantumcore.resumenes_departamento "
                "(departamento_id, repositorio_id, autor_agente_id, validador_agente_id, titulo, contenido, "
                " origen_tipo, origen_id, clasificacion_confianza, clasificacion_sensibilidad, ambito_lectura, estado) "
                "values (%s,%s,%s,%s,'Estado','primera version','trabajo',%s,'validada_departamento','interna','interno_departamento','promovido') returning id",
                (departamento, repositorio, ceo, ceo, f"doc-mem-{sufijo}"),
            )
            s1 = cursor.fetchone()[0]

            cursor.execute(
                "select estado, clasificacion_confianza, ambito_lectura "
                "from quantumcore.memorias_globales where resumen_origen_id = %s",
                (s1,),
            )
            fila = cursor.fetchone()
            if fila != ("aprobada", "validada_global", "ecosistema"):
                raise AssertionError(f"el reflejo automático no consolidó: {fila}")

            # 2. Actualizar: versión nueva + reflejo de la nueva.
            cursor.execute(
                "select quantumcore.actualizar_resumen_departamento(%s,%s,'Estado','segunda version')",
                (s1, ceo),
            )
            s2 = cursor.fetchone()[0]
            cursor.execute(
                "select count(*) from quantumcore.resumenes_departamento "
                "where linaje_id = (select linaje_id from quantumcore.resumenes_departamento where id = %s)",
                (s2,),
            )
            if cursor.fetchone()[0] != 2:
                raise AssertionError("actualizar no creó una versión nueva")
            cursor.execute(
                "select count(*) from quantumcore.memorias_globales where resumen_origen_id = %s",
                (s2,),
            )
            if cursor.fetchone()[0] != 1:
                raise AssertionError("actualizar no reflejó la versión nueva en la general")

            # 3. Revertir: armar manual una 2da vez -> versión 2; revertir -> v3.
            cursor.execute("select quantumcore.armar_memoria_global(%s,%s)", (s2, dominus))
            m2 = cursor.fetchone()[0]
            cursor.execute(
                "select version, corrige_a_id from quantumcore.memorias_globales where id = %s",
                (m2,),
            )
            if cursor.fetchone()[0] != 2:
                raise AssertionError("armar manual no versionó")

            cursor.execute(
                "select id from quantumcore.memorias_globales where resumen_origen_id = %s and version = 1",
                (s2,),
            )
            m1 = cursor.fetchone()[0]
            cursor.execute("select quantumcore.revertir_memoria(%s,%s)", (m1, dominus))
            m3 = cursor.fetchone()[0]
            cursor.execute(
                "select version, corrige_a_id from quantumcore.memorias_globales where id = %s",
                (m3,),
            )
            if cursor.fetchone() != (3, m2):
                raise AssertionError("revertir no restauró la versión archivada")

            # 4. Borrado selectivo.
            cursor.execute("select quantumcore.borrar_memoria_global(%s,%s)", (m3, usuario_autoridad))
            if cursor.fetchone()[0] is not True:
                raise AssertionError("la autoridad no pudo borrar")

            cursor.execute("savepoint prueba_no_autoridad")
            try:
                cursor.execute("select quantumcore.borrar_memoria_global(%s,%s)", (m2, uuid.uuid4()))
                raise AssertionError("un no-autoridad pudo borrar")
            except psycopg.Error as error:
                cursor.execute("rollback to savepoint prueba_no_autoridad")
                if "solo_autoridad" not in str(error):
                    raise AssertionError(f"error inesperado: {error}")

        print("MEMORIA_EVOLUTIVA_OK reflejo automatico + actualizar + revertir + borrado selectivo")
    finally:
        conexion.rollback()
        conexion.close()


if __name__ == "__main__":
    probar()
