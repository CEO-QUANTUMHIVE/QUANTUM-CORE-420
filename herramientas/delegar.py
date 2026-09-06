"""Dominus delega un trabajo a un departamento.

Esta herramienta existe para que **cualquier sesión de cualquier IDE** pueda
hacer de Dominus sin escribir SQL a mano. Antes de esto, delegar exigía
conocer la firma de `delegar_como_dominus` y abrir una conexión propia: cada
sesión terminaba inventando su propio script, y ninguno quedaba.

    python herramientas/delegar.py --listar
    python herramientas/delegar.py fabrica-de-agentes "Redactar el README" \
        --objetivo "Explicar qué hace el módulo y cómo se corre" \
        --resultado "Un README.md en la raíz, en español" \
        --tipo liviano

El tipo de trabajo lo decide quien delega y define qué worker lo agarra.
Ante la duda, `liviano`: falla barato.

No ejecuta nada: deja el trabajo en la cola. Quien lo ejecuta es el CEO del
departamento (`ceo_departamental.py`), que puede correr en otra máquina.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.validar_fase_2_remota import cargar_configuracion  # noqa: E402

TIPOS_DE_TRABAJO = ("liviano", "pesado", "pruebas")


class DepartamentoDesconocido(SystemExit):
    """El código no corresponde a ningún departamento dado de alta."""


def clave_de_idempotencia(titulo: str, momento: datetime | None = None) -> str:
    """Arma una clave estable y legible a partir del título.

    Va con marca de tiempo porque delegar dos veces el mismo trabajo es
    legítimo -un README se reescribe-, pero el mismo pedido repetido por un
    reintento accidental dentro del mismo segundo no debe duplicar la fila.
    """
    momento = momento or datetime.now(timezone.utc)
    plano = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    corto = re.sub(r"[^a-z0-9]+", "-", plano.lower()).strip("-")[:40]
    return f"{corto or 'trabajo'}-{momento.strftime('%Y%m%d%H%M%S')}"


def listar(cursor) -> None:
    cursor.execute(
        "select codigo, nombre, estado from quantumcore.departamentos order by codigo"
    )
    print("DEPARTAMENTOS")
    for codigo, nombre, estado in cursor.fetchall():
        print(f"  {codigo:<28} {estado:<10} {nombre}")

    cursor.execute(
        """
        select d.codigo, t.estado, count(*)
        from quantumcore.trabajos t
        join quantumcore.departamentos d on d.id = t.departamento_id
        group by d.codigo, t.estado
        order by d.codigo, t.estado
        """
    )
    filas = cursor.fetchall()
    print("\nTRABAJOS")
    if not filas:
        print("  (la cola está vacía)")
    for codigo, estado, cantidad in filas:
        print(f"  {codigo:<28} {estado:<12} {cantidad}")


def delegar(cursor, codigo: str, titulo: str, objetivo: str,
            resultado: str, tipo: str) -> dict:
    cursor.execute(
        "select id from quantumcore.departamentos where codigo = %s and estado = 'activo'",
        (codigo,),
    )
    fila = cursor.fetchone()
    if fila is None:
        raise DepartamentoDesconocido(
            f"«{codigo}» no está dado de alta como departamento activo. "
            f"Mirá `python herramientas/delegar.py --listar`."
        )

    cursor.execute(
        "select quantumcore.delegar_como_dominus(%s, %s, %s, %s, %s, %s)",
        (fila[0], titulo, objetivo, resultado, clave_de_idempotencia(titulo), tipo),
    )
    return cursor.fetchone()[0]


def main() -> None:
    analizador = argparse.ArgumentParser(
        description="Dominus delega un trabajo a un departamento.",
    )
    analizador.add_argument("departamento", nargs="?",
                            help="código del departamento, p. ej. fabrica-de-agentes")
    analizador.add_argument("titulo", nargs="?", help="qué hay que hacer, en una línea")
    analizador.add_argument("--objetivo", default=None,
                            help="la instrucción completa para el agente")
    analizador.add_argument("--resultado", default=None,
                            help="cómo se sabe que el trabajo está terminado")
    analizador.add_argument("--tipo", choices=TIPOS_DE_TRABAJO, default="liviano",
                            help="cuánto pesa el trabajo; decide qué worker lo agarra")
    analizador.add_argument("--listar", action="store_true",
                            help="mostrar departamentos y estado de la cola, sin delegar")
    argumentos = analizador.parse_args()

    with psycopg.connect(**cargar_configuracion()) as conexion:
        with conexion.cursor() as cursor:
            if argumentos.listar:
                listar(cursor)
                return

            if not (argumentos.departamento and argumentos.titulo):
                analizador.error(
                    "hacen falta el departamento y el título "
                    "(o usá --listar para ver qué hay)"
                )
            if not (argumentos.objetivo and argumentos.resultado):
                analizador.error(
                    "--objetivo y --resultado son obligatorios: un agente que "
                    "no sabe qué se espera de él gasta un intento en adivinar"
                )

            salida = delegar(
                cursor, argumentos.departamento, argumentos.titulo,
                argumentos.objetivo, argumentos.resultado, argumentos.tipo,
            )
            conexion.commit()

    print(f"Delegado a {argumentos.departamento} ({argumentos.tipo})")
    print(f"  trabajo  {salida['trabajo_id']}")
    print(f"  rama     {salida['rama']}")
    print("\nPara que lo ejecute su CEO:")
    print(f"  python herramientas/ceo_departamental.py {argumentos.departamento} "
          f'"<ruta del repo>" --agente opencode:{argumentos.tipo} '
          "--modelo azure-vps/gpt-5-mini-codigo --un-ciclo")


if __name__ == "__main__":
    main()
