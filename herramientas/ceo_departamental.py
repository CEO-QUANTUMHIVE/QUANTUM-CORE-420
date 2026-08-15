"""Corre el CEO de un departamento en esta máquina.

Le da cuerpo a un CEO que hasta ahora era sólo una identidad autorizada en la
base. El proceso consulta QuantumCore, reclama los trabajos de su
departamento, se los pasa a Claude Code dentro del repositorio del módulo y
devuelve la evidencia.

La conexión sale desde acá (§5.5 del plan maestro): QuantumCore nunca entra a
esta máquina. Si apagás esto, los trabajos quedan pendientes y los retoma
cualquier otro nodo que atienda al departamento.

    python herramientas/ceo_departamental.py motor-de-voz "C:\\ruta\\al\\repo"

Con --un-ciclo hace una sola pasada y termina, que es lo que conviene para
probar.
"""

from __future__ import annotations

import argparse
import os
import secrets
import sys
import time
from hashlib import sha256
from pathlib import Path
from typing import Any

import psycopg

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.iniciar_panel import leer_variables as leer_variables_del_entorno  # noqa: E402
from herramientas.validar_fase_2_remota import cargar_configuracion  # noqa: E402
from nucleo.nodo_quantum.ejecutor_de_agente import EjecutorDeAgente  # noqa: E402
from nucleo.nodo_quantum.nodo import NodoQuantum  # noqa: E402
from nucleo.nodo_quantum.perfiles import PerfilDeEjecucion, RegistroDePerfiles  # noqa: E402
from nucleo.orquestacion.adaptador_claude_code import AdaptadorClaudeCode  # noqa: E402

ESPERA_ENTRE_CICLOS = 15  # §15: consulta de NodoQuantum cada 15 segundos


class ClienteDeControlPostgres:
    """Reclama y cierra trabajos hablando directo con el plano durable.

    Del token de reserva sólo viaja su huella: si alguien lee la base, no
    puede hacerse pasar por este nodo.
    """

    def __init__(self, configuracion: dict[str, str], departamento_id: str,
                 repositorio_id: str, agente_id: str) -> None:
        self._configuracion = configuracion
        self._departamento_id = departamento_id
        self._repositorio_id = repositorio_id
        self._agente_id = agente_id
        self._tokens: dict[str, str] = {}

    def _uno(self, consulta: str, parametros: tuple) -> Any:
        with psycopg.connect(**self._configuracion) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, parametros)
                fila = cursor.fetchone()
            conexion.commit()
        return None if fila is None else fila[0]

    def reclamar(self) -> dict[str, Any] | None:
        token = secrets.token_hex(32)
        trabajo = self._uno(
            """
            select row_to_json(t) from quantumcore.reclamar_trabajo(
              %s,%s,%s,%s,%s,interval '5 minutes'
            ) t
            """,
            (self._departamento_id, self._repositorio_id, self._agente_id,
             None, sha256(token.encode()).hexdigest()),
        )
        # La función devuelve el tipo `trabajos`, así que cuando no hay nada
        # que reclamar llega una fila de nulos, no un NULL. Sin este control
        # el nodo trataría ese vacío como un trabajo con id nulo.
        if not trabajo or trabajo.get("id") is None:
            return None
        self._tokens[str(trabajo["id"])] = token
        return trabajo

    def publicar_rechazo(self, trabajo: dict[str, Any], motivo: str) -> None:
        print(f"  RECHAZADO {trabajo.get('id')}: {motivo}")

    def publicar_resultado(self, trabajo: dict[str, Any], resultado: dict[str, Any]) -> None:
        import json
        trabajo_id = str(trabajo["id"])
        token = self._tokens.pop(trabajo_id, "")
        entrega = self._uno(
            "select quantumcore.completar_trabajo(%s,%s,%s,%s::jsonb,%s::jsonb)",
            (trabajo_id, sha256(token.encode()).hexdigest(),
             resultado.get("resumen", "")[:20000],
             json.dumps(resultado.get("evidencias", [])),
             json.dumps(resultado.get("resultado", {}))),
        )
        print(f"  ENTREGA {entrega}")


def buscar_departamento(configuracion: dict[str, str], codigo: str) -> dict[str, str]:
    """Resuelve el departamento, su repositorio y su CEO a partir del código."""
    with psycopg.connect(**configuracion) as conexion, conexion.cursor() as cursor:
        cursor.execute(
            """
            select d.id::text, d.nombre, r.id::text, r.prefijo_rama_autorizado, a.id::text, a.codigo
            from quantumcore.departamentos d
            join quantumcore.repositorios r on r.departamento_id = d.id
            join quantumcore.ceos c on c.departamento_id = d.id
            join quantumcore.agentes a on a.id = c.agente_id
            where d.codigo = %s and d.estado = 'activo'
            limit 1
            """,
            (codigo,),
        )
        fila = cursor.fetchone()
    if fila is None:
        raise SystemExit(
            f"No hay un departamento activo con código «{codigo}», o le falta "
            "repositorio o CEO. Conectalo desde el panel, pestaña Conexiones."
        )
    return {
        "departamento_id": fila[0], "nombre": fila[1], "repositorio_id": fila[2],
        "prefijo_rama": fila[3] or "quantumcore/", "agente_id": fila[4], "agente_codigo": fila[5],
    }


def main() -> None:
    analizador = argparse.ArgumentParser(description="Corre el CEO de un departamento.")
    analizador.add_argument("codigo", help="código del departamento, p. ej. motor-de-voz")
    analizador.add_argument("directorio", help="ruta local del repositorio del departamento")
    analizador.add_argument("--modelo", default="sonnet", help="modelo de Claude Code")
    analizador.add_argument(
        "--paga", choices=["suscripcion", "aws", "gcp"], default="suscripcion",
        help="quién paga el trabajo del agente: la suscripción (límite de 5 horas), "
             "los créditos de AWS por Bedrock, o los de GCP por Vertex",
    )
    analizador.add_argument("--un-ciclo", action="store_true", help="una pasada y termina")
    argumentos = analizador.parse_args()

    # El backend de Claude Code se elige por entorno, no por cuenta: es el
    # mismo usuario en los tres casos, cambia quién factura los tokens.
    if argumentos.paga == "aws":
        os.environ["CLAUDE_CODE_USE_BEDROCK"] = "1"
        os.environ.setdefault("AWS_REGION", "us-east-1")
    elif argumentos.paga == "gcp":
        os.environ["CLAUDE_CODE_USE_VERTEX"] = "1"
        # Claude en Vertex vive en us-east5, no en la región de Gemini.
        os.environ.setdefault("CLOUD_ML_REGION", "us-east5")
        proyecto = leer_variables_del_entorno().get("GCP_PROJECT", "")
        if not proyecto:
            raise SystemExit("Falta GCP_PROJECT en .env.local para usar Vertex.")
        os.environ["ANTHROPIC_VERTEX_PROJECT_ID"] = proyecto

    directorio = Path(argumentos.directorio)
    if not (directorio / ".git").is_dir():
        raise SystemExit(f"«{directorio}» no parece un repositorio Git.")

    configuracion = cargar_configuracion()
    departamento = buscar_departamento(configuracion, argumentos.codigo)

    adaptador = AdaptadorClaudeCode(
        departamento_id=departamento["departamento_id"],
        directorio=str(directorio),
        prefijo_rama=departamento["prefijo_rama"],
        modelo=argumentos.modelo,
    )

    ejecutor = EjecutorDeAgente()
    ejecutor.registrar(departamento["departamento_id"], adaptador)

    # Perfil fijo y versionado: el trabajo no puede pedir nada fuera de acá.
    # Denegación por defecto — sin red y sin secretos.
    perfiles = RegistroDePerfiles([
        PerfilDeEjecucion(
            codigo="dominus.delegacion@v1",
            repositorio_id=departamento["repositorio_id"],
            raiz_permitida=directorio.resolve(),
            acciones=frozenset({"leer", "escribir", "ejecutar_pruebas"}),
            herramientas=frozenset({"git", "pruebas", "claude-code"}),
            destinos_red=frozenset(),
            referencias_secretos=frozenset(),
            segundos_maximos=1800,
            costo_maximo=5.0,
        )
    ])

    nodo = NodoQuantum(
        ClienteDeControlPostgres(
            configuracion, departamento["departamento_id"],
            departamento["repositorio_id"], departamento["agente_id"],
        ),
        ejecutor,
        perfiles,
    )

    print(f"CEO de {departamento['nombre']} ({argumentos.codigo})")
    paga = {"suscripcion": "tu suscripción (límite de 5 h)",
            "aws": "créditos de AWS (Bedrock)",
            "gcp": "créditos de GCP (Vertex)"}[argumentos.paga]
    print(f"  agente      {departamento['agente_codigo']} con Claude Code / {argumentos.modelo}")
    print(f"  paga        {paga}")
    print(f"  repositorio {directorio}")
    print(f"  ramas       {departamento['prefijo_rama']}*  (main está prohibido)")
    print()

    while True:
        try:
            resultado = nodo.ejecutar_un_ciclo()
        except KeyboardInterrupt:
            print("\nCEO detenido. Los trabajos sin terminar vuelven a estar disponibles.")
            return
        except Exception as error:  # el nodo no se cae por un trabajo malo
            print(f"  ERROR en el ciclo: {type(error).__name__}: {error}")
            resultado = None

        if resultado is not None and resultado.estado != "sin_trabajo":
            print(f"  {resultado.estado.upper()} {resultado.trabajo_id or ''}")

        if argumentos.un_ciclo:
            if resultado is not None and resultado.estado == "sin_trabajo":
                print("No había trabajos pendientes para este departamento.")
            return

        time.sleep(ESPERA_ENTRE_CICLOS)


if __name__ == "__main__":
    main()
