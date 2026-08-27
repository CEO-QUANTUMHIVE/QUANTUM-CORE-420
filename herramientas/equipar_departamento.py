"""Deja un repositorio listo para que cualquier agente tome el rol de CEO.

La idea es que el repositorio lleve encima todo lo que hace falta para
trabajar ahí, sin que el agente tenga que averiguarlo. Se abre una sesión
adentro y ya sabe qué herramientas tiene, cómo se trabaja y qué pasó antes.

Ahora bien, hay una línea que conviene no cruzar:

**El repositorio lleva la capacidad. El plano de control lleva el estado.**

- Capacidad —skills, MCP, grafo, reglas— viaja con el repositorio, funciona
  sin red y es distinta en cada departamento. Ahí sí va adentro.
- Estado —memoria, eventos, trabajos, costos— vive en la base central,
  porque Dominus tiene que leer *a través de* todos los departamentos para
  planificar. Si la memoria estuviera desparramada en seis repositorios,
  responder «qué pasó esta semana» obligaría a clonarlos todos. Y seis
  bases son seis juegos de migraciones, retrocesos y credenciales.

`MEMORIA.md` es la excepción que confirma la regla: es una **proyección de
sólo lectura** de lo que ya está en la base, escrita en el repositorio para
que un agente tenga contexto sin consultar nada. No es una segunda fuente de
verdad; se regenera y se pisa.

    python herramientas/equipar_departamento.py fabrica-de-agentes "<ruta>"
    python herramientas/equipar_departamento.py <codigo> <ruta> --solo-memoria
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402

from herramientas.ceo_departamental import cargar_configuracion  # noqa: E402

LIMITE_DE_CONTEXTO = 10

# Servidores MCP que le sirven a cualquier departamento. Los propios de cada
# uno se agregan a mano en su `.mcp.json`; esto es el piso.
MCP_BASE = {
    "mcpServers": {
        "higgsfield": {
            "type": "http",
            "url": "https://mcp.higgsfield.ai/mcp",
        }
    }
}


def contexto(codigo: str) -> dict:
    with psycopg.connect(**cargar_configuracion()) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(
                "select id, nombre from quantumcore.departamentos where codigo = %s",
                (codigo,),
            )
            fila = cursor.fetchone()
            if fila is None:
                raise SystemExit(
                    f"«{codigo}» no es un departamento registrado. "
                    "Se da de alta con herramientas/registrar_departamento.py"
                )
            departamento_id, nombre = fila

            cursor.execute(
                "select quantumcore.contexto_de_departamento(%s::uuid, %s)",
                (departamento_id, LIMITE_DE_CONTEXTO),
            )
            datos = cursor.fetchone()[0] or {}

    datos.setdefault("departamento", {})["nombre"] = nombre
    datos["departamento"]["codigo"] = codigo
    return datos


def redactar_memoria(codigo: str, datos: dict) -> str:
    """Arma el MEMORIA.md que va a leer el agente al abrir la sesión."""
    departamento = datos.get("departamento") or {}
    repositorio = datos.get("repositorio") or {}
    resumenes = datos.get("resumenes") or []
    trabajos = datos.get("trabajos") or []
    eventos = datos.get("eventos") or []

    sello = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    lineas = [
        f"# Memoria de {departamento.get('nombre', codigo)}",
        "",
        "> Generado por `herramientas/equipar_departamento.py`. **No editar a "
        "mano**: se pisa en cada regeneración. La fuente es la base de "
        "QuantumCore; esto es una copia para leer sin conectarse.",
        "",
        f"Departamento: `{codigo}` · Actualizado: {sello}",
    ]

    if repositorio:
        prefijo = repositorio.get("prefijo_rama") or repositorio.get("prefijo_rama_autorizado")
        identificador = repositorio.get("identificador") or "(sin declarar)"
        lineas += [
            "",
            f"Repositorio: `{identificador}`"
            + (f" · ramas `{prefijo}*`" if prefijo else ""),
        ]

    lineas += ["", "## Lo aprendido", ""]
    if resumenes:
        for resumen in resumenes:
            titulo = resumen.get("titulo") or resumen.get("asunto") or "(sin título)"
            cuerpo = (resumen.get("contenido") or "").strip().replace("\n", " ")
            lineas.append(f"- **{titulo}** — {cuerpo[:400]}")
    else:
        lineas.append("_Todavía no hay resúmenes promovidos._")

    lineas += ["", "## Trabajos", ""]
    if trabajos:
        for trabajo in trabajos[:10]:
            estado = trabajo.get("estado", "?")
            lineas.append(f"- `{estado}` {trabajo.get('titulo', '(sin título)')}")
    else:
        lineas.append("_Sin trabajos registrados._")

    lineas += ["", "## Últimos eventos", ""]
    if eventos:
        for evento in eventos[:10]:
            lineas.append(f"- `{evento.get('tipo', '?')}` {evento.get('ocurrido_en', '')}")
    else:
        lineas.append("_Sin eventos._")

    lineas += [
        "",
        "---",
        "",
        "Para el detalle vivo —o para escribir memoria— hay que ir a la base:",
        "`quantumcore.contexto_de_departamento` y "
        "`quantumcore.promover_resumen_de_trabajo`.",
        "",
    ]
    return "\n".join(lineas)


def main() -> None:
    analizador = argparse.ArgumentParser(
        description="Deja un repositorio listo para que un agente sea su CEO."
    )
    analizador.add_argument("codigo", help="código del departamento")
    analizador.add_argument("ruta", help="ruta local del repositorio")
    analizador.add_argument("--solo-memoria", action="store_true",
                            help="regenera MEMORIA.md y no toca nada más")
    argumentos = analizador.parse_args()

    raiz = Path(argumentos.ruta)
    if not raiz.is_dir():
        raise SystemExit(f"«{raiz}» no existe.")

    datos = contexto(argumentos.codigo)

    memoria = raiz / "MEMORIA.md"
    memoria.write_text(redactar_memoria(argumentos.codigo, datos), encoding="utf-8")
    print(f"  MEMORIA.md      {len(datos.get('resumenes') or [])} resúmenes, "
          f"{len(datos.get('trabajos') or [])} trabajos")

    if argumentos.solo_memoria:
        return

    # `.mcp.json` no se pisa: puede tener servidores propios del departamento.
    mcp = raiz / ".mcp.json"
    if mcp.exists():
        print("  .mcp.json       ya existía, no se toca")
    else:
        mcp.write_text(json.dumps(MCP_BASE, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        print("  .mcp.json       creado con el piso común")

    skills = raiz / ".claude" / "skills"
    if skills.is_dir():
        cuantas = len([s for s in skills.iterdir() if s.is_dir()])
        print(f"  .claude/skills  {cuantas} skills propias")
    else:
        skills.mkdir(parents=True, exist_ok=True)
        print("  .claude/skills  creada, vacía — acá van las de este oficio")

    if not (raiz / "graphify-out").is_dir():
        print("  graphify-out    falta: correr «graphify» en el repositorio")

    print(f"\nListo. Se abre una sesión con:\n  cd \"{raiz}\"\n  claude")


if __name__ == "__main__":
    main()
