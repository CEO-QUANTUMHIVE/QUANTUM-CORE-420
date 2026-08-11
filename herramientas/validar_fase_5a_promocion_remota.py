"""Verificación de sólo lectura de la migración 20260811090000 (Fase 5a).

Comprueba contra la base remota, sin escribir nada:
  1. Las dos funciones registrar_resumen_promovido existen con la firma esperada.
  2. La vista api_quantumcore.departamentos_conectados existe con
     security_invoker = true.
  3. Ninguna de las dos funciones concede execute a public, anon ni authenticated.
  4. La vista concede select a authenticated y a service_role.
  5. La vista devuelve exactamente una fila por departamento (sin duplicados).
"""

from __future__ import annotations

from pathlib import Path
import sys

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion

FIRMA_ESPERADA = (
    "p_actor_usuario_id uuid, p_departamento_id uuid, p_repositorio_id uuid, "
    "p_titulo text, p_contenido text, p_origen_tipo text, p_origen_id text, "
    "p_evidencia jsonb, p_clasificacion_confianza text, "
    "p_clasificacion_sensibilidad text, p_ambito_lectura text"
)

CONSULTA_FUNCIONES = """
select n.nspname,
       p.proname,
       pg_get_function_arguments(p.oid) as argumentos,
       pg_get_function_result(p.oid)    as resultado,
       p.prosecdef                      as es_security_definer,
       p.proacl is null                 as acl_por_defecto
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
where p.proname = 'registrar_resumen_promovido'
  and n.nspname in ('quantumcore', 'api_quantumcore')
order by n.nspname;
"""

CONSULTA_VISTA = """
select c.relname, c.relkind, c.reloptions
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'api_quantumcore'
  and c.relname = 'departamentos_conectados';
"""

# aclexplode sobre proacl es la fuente de verdad: information_schema oculta
# los privilegios que no involucran al rol actual.
CONSULTA_PRIVILEGIOS_FUNCION = """
select n.nspname,
       p.proname,
       coalesce(pg_get_userbyid(nullif(a.grantee, 0)), 'PUBLIC') as beneficiario,
       a.privilege_type
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
cross join lateral aclexplode(p.proacl) a
where p.proname = 'registrar_resumen_promovido'
  and n.nspname in ('quantumcore', 'api_quantumcore')
order by n.nspname, beneficiario;
"""

CONSULTA_PRIVILEGIOS_INFORMATION_SCHEMA = """
select routine_schema, grantee, privilege_type
from information_schema.routine_privileges
where routine_name = 'registrar_resumen_promovido'
  and routine_schema in ('quantumcore', 'api_quantumcore')
  and grantee in ('PUBLIC', 'anon', 'authenticated')
order by routine_schema, grantee;
"""

CONSULTA_PRIVILEGIOS_VISTA = """
select grantee, privilege_type
from information_schema.role_table_grants
where table_schema = 'api_quantumcore'
  and table_name = 'departamentos_conectados'
  and privilege_type = 'SELECT'
order by grantee;
"""

CONSULTA_FILAS_VISTA = """
select (select count(*) from api_quantumcore.departamentos_conectados) as filas_vista,
       (select count(*) from quantumcore.departamentos)                as departamentos,
       (select count(distinct departamento_id)
          from api_quantumcore.departamentos_conectados)               as departamentos_distintos;
"""

CONSULTA_DEFINICION_VISTA = """
select pg_get_viewdef('api_quantumcore.departamentos_conectados'::regclass, true);
"""

# Comprueba el patrón "left join lateral ... limit 1" sobre datos sintéticos,
# sin tocar ninguna tabla: dos departamentos, uno con dos conexiones y otro sin
# ninguna, deben producir exactamente dos filas.
CONSULTA_PATRON_SIN_DUPLICADOS = """
with departamentos_falsos(id) as (values (1), (2)),
     conexiones_falsas(departamento_id, codigo) as (values (1, 'a'), (1, 'b'))
select count(*)                                    as filas,
       count(*) filter (where c.codigo is null)    as sin_conexion
from departamentos_falsos d
left join lateral (
  select x.codigo from conexiones_falsas x
  where x.departamento_id = d.id
  order by x.codigo
  limit 1
) c on true;
"""

ROLES_PROHIBIDOS = {"PUBLIC", "anon", "authenticated"}


def main() -> None:
    configuracion = cargar_configuracion()
    fallos: list[str] = []

    with psycopg.connect(**configuracion, autocommit=True) as conn:
        with conn.cursor() as cur:
            print("-- 1. Funciones --")
            cur.execute(CONSULTA_FUNCIONES)
            funciones = cur.fetchall()
            esquemas = {fila[0] for fila in funciones}
            for esquema, nombre, argumentos, resultado, secdef, acl_nula in funciones:
                print(f"  {esquema}.{nombre}({argumentos}) returns {resultado}")
                print(f"    security definer: {secdef} | acl por defecto: {acl_nula}")
                if argumentos != FIRMA_ESPERADA:
                    fallos.append(f"firma inesperada en {esquema}.{nombre}: {argumentos}")
                if secdef:
                    fallos.append(f"{esquema}.{nombre} es security definer")
                if acl_nula:
                    fallos.append(f"{esquema}.{nombre} conserva el acl por defecto (execute a PUBLIC)")
            for esperado in ("quantumcore", "api_quantumcore"):
                if esperado not in esquemas:
                    fallos.append(f"falta {esperado}.registrar_resumen_promovido")

            print("-- 2. Vista --")
            cur.execute(CONSULTA_VISTA)
            vista = cur.fetchone()
            if vista is None:
                fallos.append("no existe api_quantumcore.departamentos_conectados")
            else:
                nombre, tipo, opciones = vista
                print(f"  api_quantumcore.{nombre} relkind={tipo} reloptions={opciones}")
                if tipo != "v":
                    fallos.append(f"departamentos_conectados no es una vista (relkind={tipo})")
                if not opciones or "security_invoker=true" not in [o.replace(" ", "") for o in opciones]:
                    fallos.append("la vista no declara security_invoker = true")

            print("-- 3. Privilegios de las funciones --")
            cur.execute(CONSULTA_PRIVILEGIOS_FUNCION)
            for esquema, nombre, beneficiario, privilegio in cur.fetchall():
                print(f"  {esquema}.{nombre}: {privilegio} -> {beneficiario}")
                if beneficiario in ROLES_PROHIBIDOS and privilegio == "EXECUTE":
                    fallos.append(f"{esquema}.{nombre} concede execute a {beneficiario}")
            cur.execute(CONSULTA_PRIVILEGIOS_INFORMATION_SCHEMA)
            sobrantes = cur.fetchall()
            print(f"  information_schema.routine_privileges (public/anon/authenticated): {sobrantes}")
            if sobrantes:
                fallos.append(f"privilegios sobrantes en information_schema: {sobrantes}")

            print("-- 4. Privilegios de la vista --")
            cur.execute(CONSULTA_PRIVILEGIOS_VISTA)
            beneficiarios = {fila[0] for fila in cur.fetchall()}
            print(f"  select concedido a: {sorted(beneficiarios)}")
            for rol in ("authenticated", "service_role"):
                if rol not in beneficiarios:
                    fallos.append(f"la vista no concede select a {rol}")

            print("-- 5. Una fila por departamento --")
            cur.execute(CONSULTA_FILAS_VISTA)
            filas_vista, departamentos, distintos = cur.fetchone()
            print(f"  filas de la vista: {filas_vista} | departamentos: {departamentos} | distintos: {distintos}")
            if filas_vista != departamentos or distintos != departamentos:
                fallos.append("la vista duplica u omite departamentos")
            if departamentos == 0:
                print("  AVISO: no hay departamentos cargados, este conteo no prueba nada por si solo.")

            # Sin datos reales, la ausencia de duplicados se comprueba sobre la
            # definicion de la vista y sobre el patron aplicado a datos sinteticos.
            cur.execute(CONSULTA_DEFINICION_VISTA)
            definicion = cur.fetchone()[0]
            laterales = definicion.upper().count("LEFT JOIN LATERAL")
            limites = definicion.upper().count("LIMIT 1")
            print(f"  definicion de la vista: {laterales} left join lateral, {limites} limit 1")
            if laterales != 2 or limites != 2:
                fallos.append(
                    f"la vista no conserva los dos laterales acotados (laterales={laterales}, limit 1={limites})"
                )

            cur.execute(CONSULTA_PATRON_SIN_DUPLICADOS)
            filas_patron, sin_conexion = cur.fetchone()
            print(f"  patron sobre datos sinteticos: {filas_patron} filas, {sin_conexion} sin conexion")
            if filas_patron != 2 or sin_conexion != 1:
                fallos.append("el patron lateral duplica filas o pierde los departamentos sin conexion")

    print()
    if fallos:
        print("VERIFICACIÓN FALLIDA:")
        for fallo in fallos:
            print(f"  - {fallo}")
        sys.exit(1)
    print("VERIFICACIÓN CORRECTA: funciones, vista y privilegios como se esperaba.")


if __name__ == "__main__":
    main()
