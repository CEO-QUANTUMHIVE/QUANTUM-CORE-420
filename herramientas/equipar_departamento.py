"""Deja un repositorio listo para que cualquier agente tome el rol de CEO.

La idea es que el repositorio lleve encima todo lo que hace falta para
trabajar ahí, sin que el agente tenga que averiguarlo. Se abre una sesión
adentro y ya sabe qué herramientas tiene, cómo se trabaja y qué pasó antes.

Ahora bien, hay una línea que conviene no cruzar:

**El repositorio lleva la capacidad y el detalle. QuantumCore coordina.**

- Capacidad —skills, MCP, grafo, reglas y manifiesto— viaja con el repositorio.
- El detalle interno —sesiones, planes, trabajos, memoria, ingestas, procesos
  e informes— pertenece a la base propia del módulo.
- QuantumCore conserva objetivos globales, trabajos entre departamentos,
  eventos, costos agregados y resúmenes promovidos. No clona el negocio.

`MEMORIA.md` es una **proyección de sólo lectura** del contexto promovido a
QuantumCore. La memoria detallada sigue en el departamento; el archivo se
regenera y no se convierte en una segunda fuente de verdad.

    python herramientas/equipar_departamento.py fabrica-de-agentes "<ruta>"
    python herramientas/equipar_departamento.py <codigo> <ruta> --solo-memoria
    python herramientas/equipar_departamento.py <codigo> <ruta> --repositorio dueño/nombre

Un departamento puede tener varios repositorios (uno por componente). El
repositorio a equipar sale de `--repositorio` o, si no se pasa, del
`git remote` de la ruta. Si ese repositorio no está vinculado al
departamento, se corta: equiparlo con la identidad de otro repositorio
dejaría un manifiesto falso.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402

from herramientas.ceo_departamental import (  # noqa: E402
    cargar_configuracion,
    leer_variables_del_entorno,
)
from herramientas.federacion import _remoto_de, identificador_de_remoto  # noqa: E402
from nucleo.orquestacion.contrato_ceo_departamental import (  # noqa: E402
    VERSION_CONTRATO_CEO,
    crear_manifiesto_departamental,
)

LIMITE_DE_CONTEXTO = 10
INICIO_BLOQUE_CEO = "<!-- quantumhive:ceo-departamental:inicio -->"
FIN_BLOQUE_CEO = "<!-- quantumhive:ceo-departamental:fin -->"
CARPETA_PLANTILLAS = (
    Path(__file__).resolve().parents[1] / "plantillas" / "ceo_departamental"
)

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

            cursor.execute(
                "select codigo, nombre, estado from quantumcore.departamentos "
                "order by codigo"
            )
            departamentos = [
                {"codigo": fila[0], "nombre": fila[1], "estado": fila[2]}
                for fila in cursor.fetchall()
            ]
            cursor.execute(
                """
                select p.codigo, p.nombre, p.tipo, p.capacidades, p.estado,
                       p.ultima_verificacion_en, r.codigo, r.gestor, r.estado
                from quantumcore.proveedores p
                left join quantumcore.referencias_credenciales r
                  on r.id = p.referencia_credencial_id
                order by p.codigo
                """
            )
            proveedores = [
                {
                    "codigo": fila[0], "nombre": fila[1], "tipo": fila[2],
                    "capacidades": fila[3] or [], "estado": fila[4],
                    "ultima_verificacion_en": (
                        fila[5].isoformat() if fila[5] is not None else None
                    ),
                    "credencial_alias": fila[6], "gestor": fila[7],
                    "estado_credencial": fila[8],
                }
                for fila in cursor.fetchall()
            ]

    datos.setdefault("departamento", {})["nombre"] = nombre
    datos["departamento"]["codigo"] = codigo
    entorno = {**os.environ, **leer_variables_del_entorno()}
    referencias_locales = []
    for proveedor, alias, variables in (
        ("azure-vps", "azure-vps-api", ("AZURE_VPS_API_KEY",)),
        ("alibaba", "alibaba-dashscope", ("DASHSCOPE_API_KEY", "DASHSCOPE_URL")),
        ("aws-bedrock", "aws-cadena-identidad", ("AWS_BEDROCK_REGION",)),
    ):
        if all((entorno.get(variable) or "").strip() for variable in variables):
            referencias_locales.append(
                {
                    "proveedor": proveedor,
                    "alias": alias,
                    "estado": "configuracion_presente",
                    "requiere_prueba_real": True,
                }
            )
    datos["federacion"] = {
        "dominus": "quantumcore",
        "departamentos": departamentos,
        "proveedores": proveedores,
        "referencias_locales": referencias_locales,
    }
    return datos


def repositorios_del_departamento(datos: dict) -> list[dict]:
    """Los repositorios conectados, del más antiguo al más nuevo.

    Una base sin la migración de componentes sólo trae `repositorio`.
    """
    lista = [r for r in (datos.get("repositorios") or []) if r]
    if not lista and datos.get("repositorio"):
        lista = [datos["repositorio"]]
    return lista


def elegir_repositorio(codigo: str, datos: dict, identificador: str | None) -> dict:
    """El repositorio que se equipa, o corta si no es del departamento.

    Sin identificador (no se pasó y la ruta no tiene remoto de GitHub) se
    usa el principal, como antes.
    """
    lista = repositorios_del_departamento(datos)
    if not identificador:
        return datos.get("repositorio") or (lista[0] if lista else {})
    for repositorio in lista:
        if (repositorio.get("identificador") or "").lower() == identificador.lower():
            return repositorio
    vinculados = ", ".join(r.get("identificador") or "?" for r in lista) or "ninguno"
    raise SystemExit(
        f"«{identificador}» no está vinculado a «{codigo}» (vinculados: {vinculados}). "
        "Se vincula con herramientas/vincular_repositorio.py"
    )


def redactar_contexto_federado(codigo: str, datos: dict) -> str:
    """Manual mínimo común: ubica al CEO sin filtrar secretos ni memoria ajena."""
    federacion = datos.get("federacion") or {}
    departamentos = federacion.get("departamentos") or []
    proveedores = federacion.get("proveedores") or []
    locales = federacion.get("referencias_locales") or []
    ahora = datetime.now(timezone.utc)
    sello = ahora.strftime("%d/%m/%Y %H:%M UTC")
    lineas = [
        "# Contexto operativo de QuantumHive",
        "",
        "> Generado por QuantumCore. No editar a mano. No contiene secretos.",
        "",
        f"Departamento actual: `{codigo}` · Dominus: `quantumcore` · Actualizado: {sello}",
        "",
        "## Dónde estás parado",
        "",
        "Sos el CEO de un departamento de QuantumHive, no una empresa aislada. "
        "Gobernás sólo tu módulo; Dominus coordina objetivos y dependencias entre módulos.",
        "Tu memoria detallada permanece local. Compartís con la federación únicamente "
        "capacidades, bloqueos, decisiones interdepartamentales, hitos y métricas.",
        "",
        "## Departamentos conocidos",
        "",
    ]
    lineas.extend(
        f"- `{d['codigo']}` — {d['nombre']} (`{d['estado']}`)"
        for d in departamentos
    )
    if not departamentos:
        lineas.append("_El catálogo central no devolvió departamentos._")

    lineas += ["", "## Recursos federados registrados", ""]
    for proveedor in proveedores:
        capacidades = ", ".join(proveedor.get("capacidades") or []) or "sin declarar"
        verificacion = proveedor.get("ultima_verificacion_en") or "sin prueba reciente"
        salud_vigente = False
        if proveedor.get("ultima_verificacion_en"):
            try:
                verificada = datetime.fromisoformat(proveedor["ultima_verificacion_en"])
                salud_vigente = (ahora - verificada).total_seconds() <= 3600
            except (TypeError, ValueError):
                pass
        alias = proveedor.get("credencial_alias") or "sin referencia central"
        lineas.append(
            f"- `{proveedor['codigo']}` — {proveedor['nombre']}; estado registrado "
            f"`{proveedor['estado']}`; salud vigente: "
            f"`{'sí' if salud_vigente else 'no_verificada'}`; capacidades: {capacidades}; "
            f"credencial: `{alias}`; última verificación: {verificacion}."
        )
    if not proveedores:
        lineas.append("_Todavía no hay recursos registrados._")

    lineas += [
        "",
        "## Suscripciones detectadas en este nodo",
        "",
        "Estas entradas indican configuración presente, no salud ni cuota confirmada.",
    ]
    lineas.extend(
        f"- `{r['proveedor']}` mediante alias `{r['alias']}` — "
        "requiere una prueba real antes de usar."
        for r in locales
    )
    if not locales:
        lineas.append("_Este nodo no declaró referencias locales conocidas._")

    lineas += [
        "",
        "## Cómo trabaja un CEO dentro de QuantumHive",
        "",
        "1. Recuperá `MEMORIA.md`, este contexto, el contrato y el grafo local.",
        "2. Pedí una capacidad (`programar`, `conversar`, `extraer`, etc.); no una clave.",
        "3. QuantumCore elige proveedor y modelo por permisos, salud, cuota y costo.",
        "4. La credencial llega al proceso por referencia y sólo durante el trabajo.",
        "5. Validá el resultado real y registrá proveedor, modelo, consumo y evidencia.",
        "6. Escalá a Dominus lo interdepartamental y a Sergio lo sensible o irreversible.",
        "",
        "## Reglas de credenciales",
        "",
        "- Nunca pedir, leer, copiar, imprimir o confirmar el valor de un secreto.",
        "- Nunca guardar secretos en prompts, memoria, Graphify, logs, bases o commits.",
        "- Usar alias. `configuracion_presente` no equivale a `saludable`.",
        "- Si falta o venció una sesión, informar el alias y pedir intervención humana.",
        "- Un CEO no accede por defecto a credenciales globales ni de otro departamento.",
        "",
    ]
    return "\n".join(lineas)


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


def redactar_contrato_ceo(codigo: str, nombre: str) -> str:
    return f"""# Contrato del CEO de {nombre}

Versión: `{VERSION_CONTRATO_CEO}` · Departamento: `{codigo}`

## Autoridad

El CEO gobierna sólo este departamento. Planifica, descompone, delega,
controla dependencias, valida entregas y consolida informes. No es Alibaba,
Azure, Codex, Claude ni otro worker: esos son recursos reemplazables del pool.

## Plano de control local

La base propia del módulo conserva sesiones, planes, trabajos internos,
dependencias, entregas, memoria detallada, decisiones, hechos operativos,
ejecuciones de procesos, ingestas, informes y bandejas de eventos. La plantilla
SQL y su retroceso están en `.quantumhive/plantillas/`.

`MEMORIA.md` es una proyección para arrancar sin red; `graphify-out/` explica
el repositorio; ninguno reemplaza la base durable.

## Ciclo obligatorio

1. Recuperar memoria, estado operativo y grafo local.
2. Convertir el objetivo en trabajos con alcance y aceptación verificables.
3. Declarar dependencias antes de ejecutar y separar alcances paralelos.
4. Enrutar por capacidad, salud y costo; el pool es elástico, no una lista fija.
5. Exigir a cada worker evidencia, resultado y consumo medido.
6. Revisar, probar e integrar antes de cerrar el trabajo.
7. Registrar clientes, ingestas, procesos, despliegues, incidentes y costos.
8. Mantener el detalle local y elevar a Dominus sólo bloqueos, riesgos,
   decisiones entre departamentos, hitos verificados y métricas agregadas.

## Escalado

Se escala a Dominus cuando el asunto cruza departamentos, cambia un contrato
global, excede presupuesto o permisos, o bloquea un objetivo federado. Se
escala a Sergio cuando hace falta autoridad humana para una acción sensible,
irreversible o de costo material.
"""


def redactar_bloque_agentes(codigo: str) -> str:
    return f"""{INICIO_BLOQUE_CEO}
## Rol: CEO departamental de `{codigo}`

Esta sesión dirige una miniempresa autónoma dentro de QuantumHive. El CEO
planifica y delega; no se convierte en el worker. Antes de actuar lee
`MEMORIA.md`, `CONTEXTO_QUANTUMHIVE.md`, `.quantumhive/CONTRATO_CEO.md`,
`.quantumhive/departamento.json` y consulta `graphify-out/`.

- Crear trabajos pequeños con alcance, dependencias, aceptación y presupuesto.
- Delegar implementación y pruebas en ramas o worktrees aislados.
- Usar `python herramientas/delegar_trabajo.py ...` para dejar cada pedido en
  la cola durable; el comando delega al CEO, nunca a un proveedor concreto.
- Elegir workers por capacidad, salud y costo; ningún proveedor define al CEO.
- No ejecutar dos trabajos paralelos sobre el mismo alcance.
- Validar evidencia y recorrido real antes de integrar o declarar terminado.
- Registrar operación, ingestas, procesos, incidentes, costos e informes.
- Mantener el detalle dentro del módulo y elevar a Dominus sólo lo relevante.
- Pedir a Dominus coordinación interdepartamental y a Sergio autorizaciones
  sensibles, irreversibles o de costo material.

El pool es elástico: la concurrencia depende del plan, los alcances y los
límites vigentes; nunca de una cantidad fija de workers.
{FIN_BLOQUE_CEO}"""


def actualizar_bloque_agentes(ruta: Path, codigo: str) -> None:
    bloque = redactar_bloque_agentes(codigo)
    if ruta.exists():
        contenido = ruta.read_text(encoding="utf-8")
        inicio = contenido.find(INICIO_BLOQUE_CEO)
        fin = contenido.find(FIN_BLOQUE_CEO)
        if inicio >= 0 and fin >= inicio:
            fin += len(FIN_BLOQUE_CEO)
            nuevo = contenido[:inicio].rstrip() + "\n\n" + bloque + contenido[fin:]
        else:
            nuevo = contenido.rstrip() + "\n\n" + bloque + "\n"
    else:
        nuevo = f"# Reglas del departamento\n\n{bloque}\n"
    ruta.write_text(nuevo, encoding="utf-8")


def _combinar_piso(actual: object, piso: object) -> object:
    """Agrega campos del contrato sin borrar configuración propia del módulo."""
    if isinstance(actual, dict) and isinstance(piso, dict):
        combinado = dict(actual)
        for clave, valor in piso.items():
            combinado[clave] = (
                _combinar_piso(combinado[clave], valor)
                if clave in combinado
                else valor
            )
        return combinado
    if isinstance(actual, list) and isinstance(piso, list):
        return list(actual) + [valor for valor in piso if valor not in actual]
    return actual


def _aplicar_invariantes_manifiesto(actual: dict, piso: dict) -> dict:
    """Conserva extensiones, pero no permite desactivar garantías del contrato."""
    combinado = _combinar_piso(actual, piso)
    assert isinstance(combinado, dict)
    combinado["version_contrato"] = piso["version_contrato"]
    combinado.setdefault("departamento", {}).update(piso["departamento"])
    combinado.setdefault("ceo", {}).update(piso["ceo"])

    plano = combinado.setdefault("plano_local", {})
    tablas = list(plano.get("tablas_requeridas") or [])
    plano.update(
        {
            clave: valor
            for clave, valor in piso["plano_local"].items()
            if clave != "tablas_requeridas"
        }
    )
    plano["tablas_requeridas"] = tablas + [
        tabla
        for tabla in piso["plano_local"]["tablas_requeridas"]
        if tabla not in tablas
    ]

    combinado.setdefault("enrutamiento", {}).update(piso["enrutamiento"])
    informes = combinado.setdefault("informes", {})
    for clave in ("hechos_controlados", "elevar"):
        valores = list(informes.get(clave) or [])
        informes[clave] = valores + [
            valor for valor in piso["informes"][clave] if valor not in valores
        ]
    informes["detalle_permanece_local"] = True
    return combinado


def equipar_archivos(raiz: Path, codigo: str, datos: dict) -> None:
    """Instala el contrato portable sin pisar personalizaciones del módulo."""
    departamento = datos.get("departamento") or {}
    repositorio = datos.get("repositorio") or {}
    nombre = departamento.get("nombre") or codigo

    carpeta = raiz / ".quantumhive"
    carpeta.mkdir(parents=True, exist_ok=True)
    (raiz / "CONTEXTO_QUANTUMHIVE.md").write_text(
        redactar_contexto_federado(codigo, datos), encoding="utf-8"
    )
    (carpeta / "federacion.json").write_text(
        json.dumps(datos.get("federacion") or {}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    manifiesto_nuevo = crear_manifiesto_departamental(
        codigo=codigo,
        nombre=nombre,
        repositorio=repositorio.get("identificador"),
        prefijo_rama=(
            repositorio.get("prefijo_rama")
            or repositorio.get("prefijo_rama_autorizado")
        ),
    )
    ruta_manifiesto = carpeta / "departamento.json"
    if ruta_manifiesto.exists():
        actual = json.loads(ruta_manifiesto.read_text(encoding="utf-8"))
        codigo_actual = (actual.get("departamento") or {}).get("codigo")
        if codigo_actual and codigo_actual != codigo:
            raise SystemExit(
                f"el manifiesto pertenece a «{codigo_actual}», no a «{codigo}»"
            )
        manifiesto_nuevo = _aplicar_invariantes_manifiesto(actual, manifiesto_nuevo)
    ruta_manifiesto.write_text(
        json.dumps(manifiesto_nuevo, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    (carpeta / "CONTRATO_CEO.md").write_text(
        redactar_contrato_ceo(codigo, nombre), encoding="utf-8"
    )
    actualizar_bloque_agentes(raiz / "AGENTS.md", codigo)

    destino_plantillas = carpeta / "plantillas"
    destino_plantillas.mkdir(parents=True, exist_ok=True)
    for nombre_plantilla in (
        "plano_control_departamental.sql",
        "plano_control_departamental_down.sql",
    ):
        origen = CARPETA_PLANTILLAS / nombre_plantilla
        (destino_plantillas / nombre_plantilla).write_text(
            origen.read_text(encoding="utf-8"), encoding="utf-8"
        )

    herramientas = raiz / "herramientas"
    herramientas.mkdir(parents=True, exist_ok=True)
    delegador = herramientas / "delegar_trabajo.py"
    if not delegador.exists():
        delegador.write_text(
            (CARPETA_PLANTILLAS / "delegar_trabajo.py").read_text(encoding="utf-8"),
            encoding="utf-8",
        )

    skill = raiz / ".claude" / "skills" / "ceo-departamental"
    skill.mkdir(parents=True, exist_ok=True)
    (skill / "SKILL.md").write_text(
        "---\nname: ceo-departamental\n"
        "description: Planifica, delega, valida e informa el trabajo interno "
        "de este módulo.\n"
        "---\n\n"
        "# CEO departamental\n\n"
        "Leer `MEMORIA.md`, `CONTEXTO_QUANTUMHIVE.md`, "
        "`.quantumhive/CONTRATO_CEO.md` y el grafo local. "
        "Aplicar el ciclo del contrato; delegar la implementación en workers "
        "acotados y elevar a Dominus sólo información globalmente relevante.\n",
        encoding="utf-8",
    )


def main() -> None:
    analizador = argparse.ArgumentParser(
        description="Deja un repositorio listo para que un agente sea su CEO."
    )
    analizador.add_argument("codigo", help="código del departamento")
    analizador.add_argument("ruta", help="ruta local del repositorio")
    analizador.add_argument("--solo-memoria", action="store_true",
                            help="regenera MEMORIA.md y no toca nada más")
    analizador.add_argument("--repositorio",
                            help="dueño/nombre del repositorio a equipar; "
                                 "por omisión, el remoto de git de la ruta")
    argumentos = analizador.parse_args()

    raiz = Path(argumentos.ruta)
    if not raiz.is_dir():
        raise SystemExit(f"«{raiz}» no existe.")

    datos = contexto(argumentos.codigo)
    identificador = argumentos.repositorio or identificador_de_remoto(_remoto_de(raiz))
    datos["repositorio"] = elegir_repositorio(argumentos.codigo, datos, identificador)
    print(f"  repositorio     {datos['repositorio'].get('identificador') or '(sin declarar)'}")

    memoria = raiz / "MEMORIA.md"
    memoria.write_text(redactar_memoria(argumentos.codigo, datos), encoding="utf-8")
    print(f"  MEMORIA.md      {len(datos.get('resumenes') or [])} resúmenes, "
          f"{len(datos.get('trabajos') or [])} trabajos")

    if argumentos.solo_memoria:
        return

    equipar_archivos(raiz, argumentos.codigo, datos)
    print("  CEO fractal      manifiesto, contrato, skill, base y retroceso")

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
