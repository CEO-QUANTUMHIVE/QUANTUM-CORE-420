"""Aplica las migraciones de memoria evolutiva y las verifica contra la base.

Corre las tres migraciones (idempotentes) y después prueba de verdad, sobre
una transacción que se revierte al final para no dejar basura en producción:

  1. `actualizar_resumen_departamento` deja una versión nueva en el linaje;
  2. `armar_memoria_global` consolida aprobada/validada_global/ecosistema y,
     al correr dos veces, versiona en vez de duplicar;
  3. `revertir_memoria` restaura el contenido de una versión archivada;
  4. `borrar_memoria_global` borra siendo la autoridad, y un no-autoridad
     recibe `solo_autoridad`.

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

            # El usuario autoridad (Sergio) y su vínculo en la configuración.
            usuario_autoridad = uuid.uuid4()
            cursor.execute("insert into auth.users (id) values (%s)", (usuario_autoridad,))
            cursor.execute(
                """
                insert into quantumcore.configuracion_instancia (clave, nombre, usuario_autoridad_id)
                values ('principal', 'Principal', %s)
                on conflict (clave) do update set usuario_autoridad_id = excluded.usuario_autoridad_id
                """,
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

            # Resumen promovido por el CEO.
            cursor.execute(
                "insert into quantumcore.resumenes_departamento "
                "(departamento_id, repositorio_id, autor_agente_id, validador_agente_id, titulo, contenido, "
                " origen_tipo, origen_id, clasificacion_confianza, clasificacion_sensibilidad, ambito_lectura, estado) "
                "values (%s,%s,%s,%s,'Estado','primera version','trabajo',%s,'validada_departamento','interna','interno_departamento','promovido') returning id",
                (departamento, repositorio, ceo, ceo, f"doc-mem-{sufijo}"),
            )
            resumen = cursor.fetchone()[0]

            # 1. Actualizar: queda una versión nueva vigente en el mismo linaje.
            cursor.execute(
                "select quantumcore.actualizar_resumen_departamento(%s,%s,'Estado','segunda version')",
                (resumen, ceo),
            )
            v2 = cursor.fetchone()[0]
            cursor.execute(
                "select count(*) from quantumcore.resumenes_departamento "
                "where linaje_id = (select linaje_id from quantumcore.resumenes_departamento where id = %s)",
                (v2,),
            )
            if cursor.fetchone()[0] != 2:
                raise AssertionError("actualizar no creó una versión nueva")

            # 2. Armar la general dos veces: la primera crea, la segunda versiona.
            cursor.execute("select quantumcore.armar_memoria_global(%s,%s)", (v2, dominus))
            m1 = cursor.fetchone()[0]
            cursor.execute(
                "select estado, clasificacion_confianza, ambito_lectura from quantumcore.memorias_globales where id = %s",
                (m1,),
            )
            if cursor.fetchone() != ("aprobada", "validada_global", "ecosistema"):
                raise AssertionError("armar_memoria_global dejó estado raro")

            cursor.execute("select quantumcore.armar_memoria_global(%s,%s)", (v2, dominus))
            m2 = cursor.fetchone()[0]
            cursor.execute(
                "select version, corrige_a_id from quantumcore.memorias_globales where id = %s",
                (m2,),
            )
            if cursor.fetchone() != (2, m1):
                raise AssertionError("armar dos veces no versionó")

            # 3. Revertir a la versión archivada m1: crea m3 con su contenido.
            cursor.execute("select quantumcore.revertir_memoria(%s,%s)", (m1, dominus))
            m3 = cursor.fetchone()[0]
            cursor.execute(
                "select contenido, corrige_a_id from quantumcore.memorias_globales where id = %s",
                (m3,),
            )
            if cursor.fetchone() != ("segunda version", m2):
                raise AssertionError("revertir no restauró el contenido archivado")

            # 4. Borrado selectivo: la autoridad puede, un no-autoridad no.
            cursor.execute(
                "select quantumcore.borrar_memoria_global(%s,%s)", (m3, usuario_autoridad)
            )
            if cursor.fetchone()[0] is not True:
                raise AssertionError("la autoridad no pudo borrar")
            cursor.execute(
                "select count(*) from quantumcore.memorias_globales where id = %s", (m3,)
            )
            if cursor.fetchone()[0] != 0:
                raise AssertionError("el borrado no eliminó la fila")

            cursor.execute("savepoint prueba_no_autoridad")
            try:
                cursor.execute(
                    "select quantumcore.borrar_memoria_global(%s,%s)", (m2, uuid.uuid4())
                )
                raise AssertionError("un no-autoridad pudo borrar")
            except psycopg.Error as error:
                cursor.execute("rollback to savepoint prueba_no_autoridad")
                if "solo_autoridad" not in str(error):
                    raise AssertionError(f"error inesperado: {error}")

        print("MEMORIA_EVOLUTIVA_OK actualizar + armar + versionar + revertir + borrado selectivo")
    finally:
        conexion.rollback()
        conexion.close()


if __name__ == "__main__":
    probar()
