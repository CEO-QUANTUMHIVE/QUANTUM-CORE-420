"""Recorre el circuito de memoria de un departamento contra la base real.

Delega un trabajo, lo reclama como si fuera un nodo, deja memoria, entrega, y
comprueba que el resumen aparece en el contexto que lee el CEO general.

Sirve para verificar el camino de memoria **sin** depender de que haya un
agente de código ejecutando: lo que se prueba acá es el plano de control, no
el trabajo del agente.

    python herramientas/validar_memoria_remota.py fabrica-de-agentes

Deja un trabajo completado y un resumen promovido de verdad. La memoria es
inmutable por diseño, así que lo que escribe queda.
"""

from __future__ import annotations

import argparse
import json
import secrets
import sys
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion  # noqa: E402

BIEN, MAL = "  OK  ", " FALLA"


def main() -> None:
    analizador = argparse.ArgumentParser(description="Verifica el circuito de memoria.")
    analizador.add_argument("codigo", help="código del departamento")
    argumentos = analizador.parse_args()

    configuracion = cargar_configuracion()
    marca = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    fallas = 0

    with psycopg.connect(**configuracion) as conexion:
        with conexion.cursor() as cursor:

            cursor.execute(
                """
                select d.id::text, r.id::text, c.agente_id::text
                from quantumcore.departamentos d
                join quantumcore.repositorios r
                  on r.departamento_id = d.id and r.estado = 'conectado'
                join quantumcore.ceos c on c.departamento_id = d.id
                where d.codigo = %s and d.estado = 'activo'
                limit 1
                """,
                (argumentos.codigo,),
            )
            fila = cursor.fetchone()
            if fila is None:
                raise SystemExit(f"No hay departamento activo «{argumentos.codigo}» con repositorio y CEO.")
            departamento, repositorio, ceo = fila
            print(f"Departamento {argumentos.codigo}  ({departamento})")

            # 1. Delegar ────────────────────────────────────────────────────
            cursor.execute(
                "select quantumcore.delegar_como_dominus(%s,%s,%s,%s,%s)",
                (departamento, f"Verificación de memoria {marca}",
                 "Trabajo de verificación del circuito de memoria. No lo ejecuta ningún agente.",
                 "Queda un resumen promovido y legible en el contexto del departamento.",
                 f"verificacion-memoria-{marca}"),
            )
            delegacion: dict[str, Any] = cursor.fetchone()[0]
            trabajo = delegacion["trabajo_id"]
            print(f"{BIEN} delegado          trabajo {trabajo}")

            # 2. Reclamar como nodo ─────────────────────────────────────────
            token = secrets.token_hex(32)
            huella = sha256(token.encode()).hexdigest()
            cursor.execute(
                """
                select row_to_json(t) from quantumcore.reclamar_trabajo(
                  %s,%s,%s,%s,%s,interval '5 minutes'
                ) t
                """,
                (departamento, repositorio, ceo, None, huella),
            )
            reclamado = cursor.fetchone()[0]
            if not reclamado or reclamado.get("id") != trabajo:
                print(f"{MAL} reclamar          esperaba {trabajo}, llegó {reclamado and reclamado.get('id')}")
                fallas += 1
            else:
                print(f"{BIEN} reclamado")

            # 3. Promover memoria ───────────────────────────────────────────
            contenido = (
                f"Verificación automática del {marca}. "
                "Comprueba que un CEO de servicio puede dejar memoria autorizándose "
                "con la reserva del trabajo, sin tener usuario detrás."
            )
            cursor.execute(
                "select quantumcore.promover_resumen_de_trabajo(%s,%s,%s,%s,%s::jsonb)",
                (trabajo, huella, f"Verificación de memoria {marca}", contenido,
                 json.dumps([{"tipo": "verificacion", "automatica": True}])),
            )
            resumen = cursor.fetchone()[0]
            print(f"{BIEN} memoria promovida resumen {resumen}")

            # 4. Entregar ───────────────────────────────────────────────────
            cursor.execute(
                "select quantumcore.completar_trabajo(%s,%s,%s,%s::jsonb,%s::jsonb)",
                (trabajo, huella, "Verificación completada.", "[]", "{}"),
            )
            entrega = cursor.fetchone()[0]
            if entrega is None:
                print(f"{MAL} entregar          la reserva no era válida")
                fallas += 1
            else:
                print(f"{BIEN} entregado         entrega {entrega}")

            # 5. Que la memoria se lea ──────────────────────────────────────
            cursor.execute("select public.contexto_de_departamento(%s)", (departamento,))
            contexto = cursor.fetchone()[0]
            titulos = [r["titulo"] for r in contexto.get("resumenes", [])]
            if f"Verificación de memoria {marca}" in titulos:
                print(f"{BIEN} memoria legible   {len(titulos)} resumen(es) en el contexto")
            else:
                print(f"{MAL} memoria legible   el resumen no aparece: {titulos}")
                fallas += 1

            # 6. Que la reserva ya no sirva ─────────────────────────────────
            #
            # Va sobre un punto de retorno a propósito: esta prueba provoca un
            # error, y deshacer la transacción entera se llevaría puesto todo
            # lo anterior —incluida la memoria recién escrita— dejando una
            # verificación que dice OK sobre una base vacía.
            cursor.execute("savepoint antes_de_reintentar")
            try:
                cursor.execute(
                    "select quantumcore.promover_resumen_de_trabajo(%s,%s,%s,%s,%s::jsonb)",
                    (trabajo, huella, "No debería entrar", "No debería entrar", "[]"),
                )
                print(f"{MAL} reserva consumida se pudo escribir memoria con una reserva ya usada")
                fallas += 1
            except psycopg.errors.InsufficientPrivilege:
                cursor.execute("rollback to savepoint antes_de_reintentar")
                print(f"{BIEN} reserva consumida una reserva usada ya no deja escribir")

        conexion.commit()

    # Fuera de la transacción: lo que quedó escrito de verdad, no lo que se
    # veía desde adentro.
    with psycopg.connect(**configuracion) as conexion, conexion.cursor() as cursor:
        cursor.execute(
            "select count(*) from quantumcore.resumenes_departamento where departamento_id = %s",
            (departamento,),
        )
        cuantos = cursor.fetchone()[0]
    if cuantos > 0:
        print(f"{BIEN} persistido        {cuantos} resumen(es) en la base, ya confirmados")
    else:
        print(f"{MAL} persistido        la transacción se deshizo: no quedó nada escrito")
        fallas += 1

    print()
    print("Todo en orden." if fallas == 0 else f"{fallas} verificación(es) fallaron.")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
