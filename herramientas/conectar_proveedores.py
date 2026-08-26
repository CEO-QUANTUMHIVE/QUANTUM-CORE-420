"""Conecta los proveedores que tenés y carga el escalonamiento de modelos.

`politicas_enrutamiento` estuvo vacía desde la Fase 3. Mientras lo esté, el
enrutador cae siempre a la lista fija del código y da igual cuántos
proveedores tengas: elige el primero con credencial.

Esta herramienta hace tres cosas, en este orden:

1. Mira qué proveedores tienen credencial de verdad en `.env.local`.
2. Los registra en la base y los marca `saludable` —`seleccionar_proveedor`
   descarta los que no lo estén, así que sin esto ninguna política elige.
3. Carga el escalonamiento: qué cerebro atiende cada capacidad y cada peso.

El escalonamiento vive en `ESCALONES`, más abajo, y está pensado para que lo
edites. Sólo se cargan las filas de proveedores que existan de verdad: pedir
Bedrock sin sesión de AWS no rompe nada, se saltea.

    python herramientas/conectar_proveedores.py            # muestra qué haría
    python herramientas/conectar_proveedores.py --aplicar  # lo hace
    python herramientas/conectar_proveedores.py --aplicar --departamento motor-de-voz
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402

from herramientas.ceo_departamental import (  # noqa: E402
    cargar_configuracion,
    leer_variables_del_entorno,
)
from nucleo.proveedores.registro import RegistroDeProveedores  # noqa: E402

# ── El escalonamiento ─────────────────────────────────────────────────────
#
# (capacidad, tipo_trabajo, [(proveedor, modelo o None, prioridad), ...])
#
# `capacidad` es qué hay que saber hacer y se compara exacto. `tipo_trabajo`
# es cuánto pesa y admite el comodín `*`. Gana la prioridad más alta entre
# los proveedores disponibles, así que las de abajo son la red de seguridad.
#
# `modelo` en None significa «el que declare el proveedor por defecto».

ESCALONES: tuple[tuple[str, str, list[tuple[str, str | None, int]]], ...] = (
    # Dominus conversando y planificando: acá se justifica el mejor cerebro.
    ("conversar", "*", [
        ("aws-bedrock", "global.anthropic.claude-fable-5", 90),
        ("aws-bedrock", "global.anthropic.claude-opus-5", 80),
        ("groq", "openai/gpt-oss-120b", 50),
        ("omniroute", None, 30),
    ]),
    # Trabajo liviano: escribir archivos y nada más. Gratis primero.
    ("programar", "liviano", [
        ("omniroute", None, 90),
        ("nvidia-nim", "qwen/qwen2.5-coder-32b-instruct", 80),
        ("groq", "openai/gpt-oss-120b", 70),
        ("aws-bedrock", "amazon.nova-2-lite-v1:0", 40),
    ]),
    # Trabajo pesado: hay que razonar de verdad sobre el código.
    ("programar", "pesado", [
        ("aws-bedrock", "global.anthropic.claude-opus-5", 90),
        ("aws-bedrock", "global.anthropic.claude-sonnet-5", 80),
        ("azure", None, 50),
        ("groq", "openai/gpt-oss-120b", 30),
    ]),
    # Pruebas: mismo peso que lo pesado, se separa para poder moverlo aparte.
    ("programar", "pruebas", [
        ("aws-bedrock", "global.anthropic.claude-sonnet-5", 90),
        ("groq", "openai/gpt-oss-120b", 40),
        ("omniroute", None, 20),
    ]),
)


def proveedores_disponibles() -> list:
    entorno = {**os.environ, **leer_variables_del_entorno()}
    registro = RegistroDeProveedores(entorno)
    return registro.listar_disponibles()


def main() -> None:
    analizador = argparse.ArgumentParser(
        description="Registra los proveedores con credencial y carga el escalonamiento."
    )
    analizador.add_argument("--aplicar", action="store_true",
                            help="escribe en la base; sin esto sólo muestra")
    analizador.add_argument("--departamento", default=None,
                            help="código de departamento; sin esto las políticas son globales")
    argumentos = analizador.parse_args()

    declarados = proveedores_disponibles()
    codigos = {p.codigo for p in declarados}

    print("Proveedores con credencial en .env.local:")
    if not declarados:
        raise SystemExit(
            "  (ninguno)\n\nCon una sola clave alcanza para empezar: GROQ_API_KEY."
        )
    for proveedor in declarados:
        print(f"  {proveedor.codigo:14} {proveedor.nombre}")

    alcance = f"departamento «{argumentos.departamento}»" if argumentos.departamento else "global"
    print(f"\nEscalonamiento a cargar ({alcance}):")

    planificadas: list[tuple[str, str, str, str | None, int]] = []
    for capacidad, tipo, candidatos in ESCALONES:
        print(f"\n  {capacidad} / {tipo}")
        for codigo, modelo, prioridad in candidatos:
            if codigo not in codigos:
                print(f"    -- {codigo:14} (sin credencial, se saltea)")
                continue
            print(f"    ok {codigo:14} prioridad {prioridad:3}  {modelo or '(por defecto)'}")
            planificadas.append((capacidad, tipo, codigo, modelo, prioridad))

    if not planificadas:
        raise SystemExit("\nNinguna política quedaría cargada con lo que hay.")

    if not argumentos.aplicar:
        print(f"\n{len(planificadas)} políticas. Nada se escribió: agregá --aplicar.")
        return

    usados = sorted({codigo for _, _, codigo, _, _ in planificadas})
    with psycopg.connect(**cargar_configuracion()) as conexion:
        with conexion.cursor() as cursor:
            for codigo in usados:
                declarado = next(p for p in declarados if p.codigo == codigo)
                cursor.execute(
                    "select quantumcore.registrar_proveedor(%s,%s,%s,%s,%s,%s)",
                    (codigo, declarado.nombre[:200], "ia",
                     ["conversar", "programar"], None, declarado.notas[:500]),
                )
                # `registrar_proveedor` deja `pendiente` y `seleccionar_proveedor`
                # exige `saludable`: sin este paso la política nunca se elige.
                cursor.execute(
                    "select quantumcore.marcar_salud_de_proveedor(%s,%s,%s)",
                    (codigo, "saludable", "credencial presente en .env.local"),
                )

            for capacidad, tipo, codigo, modelo, prioridad in planificadas:
                cursor.execute(
                    """select quantumcore.registrar_politica_enrutamiento(
                           %s,%s,%s,%s,%s::integer,%s::numeric,%s)""",
                    (codigo, capacidad, tipo, modelo, prioridad, None,
                     argumentos.departamento),
                )
        conexion.commit()

    print(f"\nListo: {len(usados)} proveedores saludables, "
          f"{len(planificadas)} políticas activas.")


if __name__ == "__main__":
    main()
