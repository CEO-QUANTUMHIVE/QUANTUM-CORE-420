"""El mapa de la federación: qué carpeta es qué departamento.

No hay archivo de configuración a propósito. Cada repositorio clonado declara
su origen en `git remote`, y la base guarda ese mismo identificador en
`repositorios`. Con esas dos puntas alcanza para saber qué es qué.

Una lista mantenida a mano se desincroniza el día que alguien clona un repo
nuevo y se olvida de agregarlo; el remoto de git no se olvida.

Todo módulo de QuantumHive lleva la misma fórmula, y QuantumCore es uno más
—el que además tiene el enrutador, los proveedores y la orquestación—:

    .claude/skills/   el oficio propio del módulo
    .mcp.json         las herramientas externas que necesita
    graphify-out/     el mapa de su código
    AGENTS.md         las reglas
    MEMORIA.md        proyección de su memoria, para leer sin conectarse

    python herramientas/federacion.py
    python herramientas/federacion.py --raiz "C:\ruta\a\la\federacion"
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Lo que hace que una carpeta sea un módulo y no sólo un repositorio.
FORMULA = (".claude/skills", ".mcp.json", "graphify-out", "AGENTS.md", "MEMORIA.md")

_REMOTO = re.compile(
    r"^(?:https?://|ssh://)?(?:[^@/]+@)?github\.com[:/](?P<id>[^/]+/[^/]+?)(?:\.git)?/?$"
)


def identificador_de_remoto(remoto: str) -> str | None:
    """`owner/repo` a partir de la URL de origen, o `None` si no es GitHub.

    Las mayúsculas se conservan: la base guarda el identificador tal cual lo
    escribe GitHub, y ahí `SOLO-MOTOR-DE-VOZ-` no es lo mismo que en
    minúsculas.
    """
    encontrado = _REMOTO.match((remoto or "").strip())
    return encontrado.group("id") if encontrado else None


@dataclass(frozen=True)
class Modulo:
    carpeta: Path
    identificador: str | None
    departamento: str | None

    @property
    def registrado(self) -> bool:
        return self.departamento is not None

    def faltantes(self) -> list[str]:
        """Qué le falta de la fórmula, en el orden en que conviene agregarlo."""
        return [pieza for pieza in FORMULA if not (self.carpeta / pieza).exists()]


def _remoto_de(carpeta: Path) -> str:
    proceso = subprocess.run(
        ["git", "-C", str(carpeta), "remote", "get-url", "origin"],
        capture_output=True, text=True, timeout=30,
    )
    return proceso.stdout.strip() if proceso.returncode == 0 else ""


def descubrir_modulos(raiz: Path | str, registrados: dict[str, str]) -> list[Modulo]:
    """Recorre la federación y arma el mapa.

    Args:
        raiz: carpeta que contiene los repositorios clonados.
        registrados: `identificador -> código de departamento`, de la base.

    El orden es alfabético y estable: a cada módulo se le va a asignar un
    puerto por su lugar en la lista, y no queremos que bailen entre corridas.
    """
    raiz = Path(raiz)
    modulos: list[Modulo] = []
    for carpeta in sorted(p for p in raiz.iterdir() if p.is_dir()):
        if not (carpeta / ".git").exists():
            continue
        identificador = identificador_de_remoto(_remoto_de(carpeta))
        modulos.append(Modulo(
            carpeta=carpeta,
            identificador=identificador,
            departamento=registrados.get(identificador or ""),
        ))
    return modulos


def registrados_en_la_base() -> dict[str, str]:
    """`identificador -> código`, leído de `repositorios` y `departamentos`."""
    import psycopg

    from herramientas.ceo_departamental import cargar_configuracion

    with psycopg.connect(**cargar_configuracion()) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                """
                select r.identificador_externo, d.codigo
                from quantumcore.repositorios r
                join quantumcore.departamentos d on d.id = r.departamento_id
                """
            )
            return {fila[0]: fila[1] for fila in cursor.fetchall() if fila[0]}


def main() -> None:
    analizador = argparse.ArgumentParser(description="Mapa de la federación QuantumHive.")
    analizador.add_argument(
        "--raiz", default=str(Path(__file__).resolve().parents[2]),
        help="carpeta con los repositorios; por defecto, la que contiene a QuantumCore",
    )
    argumentos = analizador.parse_args()

    try:
        registrados = registrados_en_la_base()
    except Exception as error:  # noqa: BLE001 - sin base igual sirve el mapa
        print(f"(sin base: {type(error).__name__}) — se muestra sólo lo local\n")
        registrados = {}

    modulos = descubrir_modulos(argumentos.raiz, registrados)
    if not modulos:
        raise SystemExit(f"No hay repositorios en «{argumentos.raiz}».")

    print(f"Federación en {argumentos.raiz}\n")
    for modulo in modulos:
        marca = "OK" if modulo.registrado else "--"
        destino = modulo.departamento or "(sin dar de alta)"
        print(f"  {marca} {modulo.carpeta.name}")
        print(f"     origen        {modulo.identificador or '(sin remoto de GitHub)'}")
        print(f"     departamento  {destino}")
        faltantes = modulo.faltantes()
        print(f"     fórmula       {'completa' if not faltantes else 'falta ' + ', '.join(faltantes)}")
        print()

    sueltos = [m for m in modulos if not m.registrado]
    if sueltos:
        print("Para dar de alta los que faltan:")
        for modulo in sueltos:
            print(f"  python herramientas/registrar_departamento.py  # {modulo.carpeta.name}")


if __name__ == "__main__":
    main()
