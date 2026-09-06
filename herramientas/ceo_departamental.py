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
from nucleo.orquestacion.adaptador_codex import AdaptadorCodex  # noqa: E402
from nucleo.orquestacion.adaptador_opencode_cli import AdaptadorOpenCodeCLI  # noqa: E402
from nucleo.orquestacion.adaptador_harness import AdaptadorHarness  # noqa: E402
from nucleo.orquestacion.adaptador_modelo_directo import AdaptadorModeloDirecto  # noqa: E402
from nucleo.proveedores.enrutador import EnrutadorDeProveedores  # noqa: E402
from nucleo.proveedores.registro import RegistroDeProveedores  # noqa: E402

ESPERA_ENTRE_CICLOS = 15  # §15: consulta de NodoQuantum cada 15 segundos


class ClienteDeControlPostgres:
    """Reclama y cierra trabajos hablando directo con el plano durable.

    Del token de reserva sólo viaja su huella: si alguien lee la base, no
    puede hacerse pasar por este nodo.
    """

    def __init__(self, configuracion: dict[str, str], departamento_id: str,
                 repositorio_id: str, agente_id: str,
                 tipos_trabajo: frozenset[str] | None = None) -> None:
        self._configuracion = configuracion
        self._departamento_id = departamento_id
        self._repositorio_id = repositorio_id
        self._agente_id = agente_id
        self._tipos_trabajo = (
            None
            if tipos_trabajo is None or "*" in tipos_trabajo
            else sorted(set(tipos_trabajo))
        )
        self._tokens: dict[str, str] = {}

    def _uno(self, consulta: str, parametros: tuple) -> Any:
        with psycopg.connect(**self._configuracion) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta, parametros)
                fila = cursor.fetchone()
            conexion.commit()
        return None if fila is None else fila[0]

    def reclamar(self) -> dict[str, Any] | None:
        """Reclama un trabajo y después pregunta cuál quedó reservado.

        Son dos consultas en la misma transacción a propósito. `reclamar_trabajo`
        devuelve el tipo `trabajos`, y leerlo con `row_to_json` sobre el alias de
        la función daba una fila de nulos **aunque la reserva se hubiera creado
        de verdad**: el trabajo quedaba tomado en la base y el nodo creía que no
        había nada. Se agotaban los reintentos sin que nadie ejecutara nada.

        Preguntar «qué reservé yo», identificándose con la huella del token
        recién generado, no admite esa ambigüedad: o hay una reserva activa con
        esa huella, o no reclamamos nada.
        """
        token = secrets.token_hex(32)
        huella = sha256(token.encode()).hexdigest()

        with psycopg.connect(**self._configuracion) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    select quantumcore.reclamar_trabajo(
                      %s,%s,%s,%s,%s,interval '5 minutes',%s::text[]
                    )
                    """,
                    (self._departamento_id, self._repositorio_id,
                     self._agente_id, None, huella, self._tipos_trabajo),
                )
                cursor.execute(
                    """
                    select row_to_json(t)
                    from quantumcore.trabajos t
                    join quantumcore.reservas r on r.trabajo_id = t.id
                    where r.huella_token = %s and r.estado = 'activa'
                    """,
                    (huella,),
                )
                fila = cursor.fetchone()
            conexion.commit()

        if fila is None or not fila[0]:
            return None
        trabajo = fila[0]
        self._tokens[str(trabajo["id"])] = token
        return trabajo

    def renovar_reserva(self, trabajo_id: str, segundos: int) -> bool:
        """Extiende la reserva del trabajo, best-effort.

        `reclamar_trabajo` reserva por 5 minutos, pero el perfil permite hasta
        `segundos_maximos`. Sin esta extensión, un trabajo largo pierde la
        reserva a mitad de camino y se reintenta en paralelo. Si ya venció, no
        se puede revivir: devuelve ``False`` y no levanta.
        """
        token = self._tokens.get(trabajo_id, "")
        if not token:
            return False
        huella = sha256(token.encode()).hexdigest()
        try:
            return self._uno(
                "select quantumcore.renovar_reserva(%s,%s,make_interval(secs => %s))",
                (trabajo_id, huella, segundos),
            ) is True
        except Exception:
            return False

    def publicar_rechazo(self, trabajo: dict[str, Any], motivo: str) -> None:
        """Deja el motivo escrito en la base, no sólo en esta pantalla.

        Un trabajo que falla sin dejar rastro obliga a mirar la terminal de
        quien lo corrió, que casi nunca está a mano. Con el motivo guardado,
        el estado del departamento se lee desde el panel.
        """
        trabajo_id = str(trabajo["id"])
        token = self._tokens.pop(trabajo_id, "")
        print(f"  RECHAZADO {trabajo_id}: {motivo}")
        try:
            rechazado = self._uno(
                "select quantumcore.rechazar_trabajo(%s,%s,%s,%s,%s)",
                (trabajo_id, sha256(token.encode()).hexdigest(), motivo[:500], None, None),
            )
            if rechazado is not True:
                print(f"  (el rechazo NO quedó escrito en la base: {trabajo_id})")
        except Exception as error:  # el rechazo no puede tapar la falla original
            print(f"  (no se pudo registrar el rechazo: {type(error).__name__}: {error})")

    def publicar_resultado(self, trabajo: dict[str, Any], resultado: dict[str, Any]) -> None:
        """Deja memoria y entrega, en una sola transacción.

        El resumen va primero a propósito. La puerta de la Fase 5a pide que el
        trabajo termine con «rama, evidencia y resumen promovido»: si la
        memoria no se puede escribir, el trabajo no se cierra y vuelve a
        intentarse. Las dos operaciones comparten transacción para que no
        quede memoria de un trabajo que nunca se entregó, ni al revés.
        """
        import json

        trabajo_id = str(trabajo["id"])
        token = self._tokens.pop(trabajo_id, "")
        huella = sha256(token.encode()).hexdigest()

        titulo = str(trabajo.get("titulo") or "Trabajo sin título")[:300]
        contenido = self._contenido_de_memoria(trabajo, resultado)
        evidencias = resultado.get("evidencias", [])

        with psycopg.connect(**self._configuracion) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    "select quantumcore.promover_resumen_de_trabajo(%s,%s,%s,%s,%s::jsonb)",
                    (trabajo_id, huella, titulo, contenido, json.dumps(evidencias)),
                )
                resumen_id = cursor.fetchone()[0]

                cursor.execute(
                    "select quantumcore.completar_trabajo(%s,%s,%s,%s::jsonb,%s::jsonb)",
                    (trabajo_id, huella, resultado.get("resumen", "")[:20000],
                     json.dumps(evidencias), json.dumps(resultado.get("resultado", {}))),
                )
                entrega = cursor.fetchone()[0]

                if entrega is None:
                    # completar_trabajo devolvió null: la reserva ya no está
                    # activa. Levantar hace que el `with conexion` haga
                    # rollback, así no queda memoria promovida de un trabajo
                    # que no se entregó.
                    raise RuntimeError(
                        f"completar_trabajo no entregó el trabajo {trabajo_id}: "
                        "la reserva ya no está activa"
                    )
            conexion.commit()

        print(f"  MEMORIA {resumen_id}")
        print(f"  ENTREGA {entrega}")

        # El consumo se registra después de la entrega y por separado: medir
        # el gasto no puede arriesgar un trabajo ya entregado.
        self._registrar_costo(trabajo_id, resultado)

    def _registrar_costo(self, trabajo_id: str, resultado: dict[str, Any]) -> None:
        """Registra el consumo en `costos`, en su propia conexión y sin tirar.

        Va después de la entrega a propósito: si medir el gasto falla, el
        trabajo ya quedó entregado y no se pierde por eso. La clave de
        idempotencia es por trabajo, así que un reintento no suma dos veces.
        Si el costo registrado pasa un tope, `registrar_costo` llama a
        `excede_limite` y frena los próximos trabajos del departamento.
        """
        import json

        detalle = resultado.get("resultado") or {}
        importe = detalle.get("costo_usd") or 0.0
        tokens_entrada = int(detalle.get("tokens_entrada") or 0)
        tokens_salida = int(detalle.get("tokens_salida") or 0)
        segundos = int(detalle.get("segundos") or 0)
        modelo = detalle.get("modelo")
        clave = f"trabajo:{trabajo_id}:entrega"
        detalle_json = json.dumps({
            "proveedor": detalle.get("proveedor"),
            "agente": detalle.get("agente"),
        })
        try:
            self._uno(
                # Los tipos van explícitos: la firma pide uuid/numeric/bigint y
                # psycopg manda unknown/double precision/smallint, con lo que la
                # resolución de sobrecarga falla y el gasto no se registra.
                "select quantumcore.registrar_costo("
                "%s::uuid,%s::uuid,%s::uuid,%s::uuid,%s::uuid,"
                "%s::text,%s::numeric,%s::bigint,%s::bigint,%s::integer,"
                "%s::text,%s::jsonb)",
                (self._departamento_id, trabajo_id, None, None, None,
                 modelo, importe, tokens_entrada, tokens_salida, segundos,
                 clave, detalle_json),
            )
        except Exception as error:
            print(f"  (no se pudo registrar el costo: {type(error).__name__}: {error})")

    @staticmethod
    def _contenido_de_memoria(trabajo: dict[str, Any], resultado: dict[str, Any]) -> str:
        """Lo que queda escrito en la memoria del departamento.

        Es lo que va a leer el CEO general la próxima vez que le pregunten por
        este departamento, así que lleva el pedido y no sólo la respuesta: sin
        saber qué se pidió, el relato del agente no se entiende solo.

        La columna exige entre 1 y 20000 caracteres, así que nunca puede
        quedar vacía.
        """
        control = trabajo.get("instruccion_control") or {}
        pedido = control.get("control") or {}
        partes = []

        if pedido.get("descripcion"):
            partes.append(f"Se pidió: {pedido['descripcion']}")
        if pedido.get("resultado_esperado"):
            partes.append(f"Se esperaba: {pedido['resultado_esperado']}")
        if control.get("rama"):
            partes.append(f"Rama: {control['rama']}")

        relato = (resultado.get("resumen") or "").strip()
        partes.append(f"El agente reportó: {relato}" if relato
                      else "El agente no dejó reporte.")

        return "\n\n".join(partes)[:20000]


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


CLASES_DE_AGENTE = ("modelo", "claude-code", "codex", "opencode", "harness")

VARIABLES_OPENCODE_POR_PROVEEDOR = {
    "azure-vps": "AZURE_VPS_API_KEY",
}


def preparar_entorno_opencode(modelo: str | None) -> None:
    """Carga sólo la credencial que necesita el proveedor OpenCode elegido.

    Los modelos directos ya reciben una copia explícita de ``.env.local``, pero
    OpenCode es un proceso hijo y sólo ve ``os.environ``. No volcamos todas las
    variables privadas al worker: se permite únicamente la clave asociada al
    prefijo del modelo solicitado.
    """
    proveedor = str(modelo or "").partition("/")[0]
    variable = VARIABLES_OPENCODE_POR_PROVEEDOR.get(proveedor)
    if not variable:
        return

    valor = os.environ.get(variable) or leer_variables_del_entorno().get(variable, "")
    if not valor:
        raise SystemExit(
            f"Falta {variable} en el entorno o .env.local para usar {proveedor} en OpenCode."
        )
    os.environ[variable] = valor


class EspecificacionDeAgenteInvalida(ValueError):
    """Un `--agente` desconocido, mal escrito, o que le pisa el tipo a otro."""


def analizar_agentes(especificaciones: list[str] | None) -> list[tuple[str, str]]:
    """Traduce los `--agente` a pares `(clase, tipo_trabajo)`.

    Un departamento no tiene por qué atenderse con un solo worker: Claude Code
    sirve para lo pesado —correr pruebas, refactorizar— y el modelo directo
    para lo liviano, que es la mayoría y no justifica gastar créditos.
    `EjecutorDeAgente` ya sabe repartir por `(departamento, tipo_trabajo)`;
    esto es lo que le da de comer.

    `"modelo"` atiende todo el departamento —comodín `*`—; `"codex:pruebas"`
    atiende sólo los trabajos de ese tipo. Sin declarar nada queda el modelo
    directo de comodín: es el piso que no depende de ninguna CLI instalada.

    Varios agentes para el mismo tipo **no** son ambiguos: forman una cadena de
    respaldo en el orden en que se declararon. `codex:liviano opencode:liviano`
    quiere decir «probá Codex —suscripción, gratis al margen—, y si se queda
    sin cuota, caé a OpenCode». El ejecutor recorre la cadena; el primero que
    deja trabajo escrito la corta. Sólo se rechaza el duplicado exacto —la misma
    clase para el mismo tipo—, que no agrega un respaldo, repite el primero.
    """
    if not especificaciones:
        return [("modelo", "*")]

    pares: list[tuple[str, str]] = []
    vistos: set[tuple[str, str]] = set()
    for cruda in especificaciones:
        clase, separador, tipo = str(cruda).partition(":")
        clase = clase.strip()
        tipo = tipo.strip() if separador else "*"

        if not clase:
            raise EspecificacionDeAgenteInvalida(
                f"«{cruda}» no dice qué agente usar antes de los dos puntos"
            )
        if clase not in CLASES_DE_AGENTE:
            raise EspecificacionDeAgenteInvalida(
                f"agente desconocido «{clase}»; los válidos son "
                + ", ".join(CLASES_DE_AGENTE)
            )
        if separador and not tipo:
            raise EspecificacionDeAgenteInvalida(
                f"«{cruda}» abre los dos puntos y no dice para qué tipo de trabajo"
            )
        if (clase, tipo) in vistos:
            donde = "de comodín" if tipo == "*" else f"para «{tipo}»"
            raise EspecificacionDeAgenteInvalida(
                f"«{clase}» {donde} está declarado dos veces: repetir la misma "
                "clase no agrega un respaldo, sólo el mismo agente otra vez"
            )

        vistos.add((clase, tipo))
        pares.append((clase, tipo))

    return pares


def main() -> None:
    analizador = argparse.ArgumentParser(description="Corre el CEO de un departamento.")
    analizador.add_argument("codigo", help="código del departamento, p. ej. motor-de-voz")
    analizador.add_argument("directorio", help="ruta local del repositorio del departamento")
    analizador.add_argument(
        "--agente", action="append", default=None, metavar="CLASE[:TIPO]",
        help="quién hace el trabajo: «modelo» habla directo con la API que tengas "
             "configurada y no necesita nada instalado; «claude-code» y «codex» usan "
             "su CLI, que tiene que estar instalada y con sesión abierta. Se puede "
             "repetir para repartir el departamento por tipo de trabajo: "
             "«--agente modelo --agente claude-code:refactor» deja al modelo directo "
             "de comodín y manda los refactors a Claude Code. Sin nada, «modelo»",
    )
    analizador.add_argument("--modelo", default=None,
                            help="modelo a usar; por defecto el del proveedor elegido")
    analizador.add_argument("--proveedor", default=None,
                            help="proveedor de modelos (groq, openai, azure…)")
    analizador.add_argument(
        "--paga", choices=["suscripcion", "aws", "gcp"], default="suscripcion",
        help="quién paga el trabajo del agente: la suscripción (límite de 5 horas), "
             "los créditos de AWS por Bedrock, o los de GCP por Vertex. Sólo aplica "
             "con --agente claude-code: Codex no tiene ese camino, siempre es la "
             "suscripción de ChatGPT",
    )
    analizador.add_argument(
        "--directorio-cuenta", default=None,
        help="con --agente claude-code o codex: carpeta con la sesión de OTRA cuenta "
             "—CLAUDE_CONFIG_DIR o CODEX_HOME, según corresponda—, para departamentos "
             "que usan un correo distinto al que ya está logueado en esta máquina",
    )
    analizador.add_argument("--un-ciclo", action="store_true", help="una pasada y termina")
    argumentos = analizador.parse_args()

    try:
        agentes = analizar_agentes(argumentos.agente)
    except EspecificacionDeAgenteInvalida as error:
        raise SystemExit(str(error)) from error

    clases = {clase for clase, _ in agentes}

    if "codex" in clases and argumentos.paga != "suscripcion":
        raise SystemExit(
            "Codex no tiene camino de Bedrock ni de Vertex: siempre corre con la "
            "suscripción de ChatGPT. Sacá --paga o dejalo en «suscripcion»."
        )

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

    def construir(clase: str):
        """Arma el adaptador de una clase. Los flags de modelo valen para todos."""
        if clase == "claude-code":
            if argumentos.directorio_cuenta:
                os.environ["CLAUDE_CONFIG_DIR"] = argumentos.directorio_cuenta
            return AdaptadorClaudeCode(
                departamento_id=departamento["departamento_id"],
                directorio=str(directorio),
                prefijo_rama=departamento["prefijo_rama"],
                modelo=argumentos.modelo or "sonnet",
            )
        if clase == "harness":
            # Ejecuta comandos como Claude Code, pero paga con clave de API.
            # El proveedor y el modelo los resuelve la configuración de dsh.
            return AdaptadorHarness(
                departamento_id=departamento["departamento_id"],
                directorio=str(directorio),
                prefijo_rama=departamento["prefijo_rama"],
            )
        if clase == "opencode":
            # Trae su propio catálogo gratis -`opencode/*-free`- y los de
            # `opencode-go/*`. Sin --modelo usa el de su sesión.
            preparar_entorno_opencode(argumentos.modelo)
            return AdaptadorOpenCodeCLI(
                departamento_id=departamento["departamento_id"],
                directorio=str(directorio),
                prefijo_rama=departamento["prefijo_rama"],
                modelo=argumentos.modelo,
            )
        if clase == "codex":
            return AdaptadorCodex(
                departamento_id=departamento["departamento_id"],
                directorio=str(directorio),
                prefijo_rama=departamento["prefijo_rama"],
                modelo=argumentos.modelo,
                directorio_config=argumentos.directorio_cuenta,
            )
        # El entorno del proceso no trae el .env.local: hay que cargarlo para
        # que el registro encuentre las claves.
        entorno = {**os.environ, **leer_variables_del_entorno()}
        registro = RegistroDeProveedores(entorno)
        if not registro.listar_disponibles():
            raise SystemExit(
                "Ningún proveedor tiene credencial en .env.local. Con una sola "
                "—GROQ_API_KEY, por ejemplo— alcanza."
            )
        return AdaptadorModeloDirecto(
            departamento_id=departamento["departamento_id"],
            directorio=str(directorio),
            prefijo_rama=departamento["prefijo_rama"],
            enrutador=EnrutadorDeProveedores(
                registro,
                conexion_db=configuracion,
            ),
            proveedor=argumentos.proveedor,
            modelo=argumentos.modelo,
        )

    # Un adaptador por clase declarada, aunque atienda varios tipos: levantar
    # dos veces la misma CLI no aporta nada y duplica el costo de arranque.
    construidos: dict[str, Any] = {}
    ejecutor = EjecutorDeAgente()
    for clase, tipo in agentes:
        if clase not in construidos:
            construidos[clase] = construir(clase)
        ejecutor.registrar(departamento["departamento_id"], construidos[clase], tipo)

    # Perfil fijo y versionado: el trabajo no puede pedir nada fuera de acá.
    # Denegación por defecto — sin red y sin secretos.
    perfiles = RegistroDePerfiles([
        PerfilDeEjecucion(
            codigo="dominus.delegacion@v1",
            repositorio_id=departamento["repositorio_id"],
            raiz_permitida=directorio.resolve(),
            acciones=frozenset({"leer", "escribir", "ejecutar_pruebas"}),
            herramientas=frozenset({"git", "pruebas", "claude-code", "codex", "opencode"}),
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
            frozenset(tipo for _, tipo in agentes),
        ),
        ejecutor,
        perfiles,
    )

    print(f"CEO de {departamento['nombre']} ({argumentos.codigo})")
    print(f"  identidad   {departamento['agente_codigo']}")
    for clase, tipo in agentes:
        descripcion = construidos[clase].describir()
        if clase == "claude-code":
            quien = f"Claude Code / {descripcion.get('modelo')}"
            paga = {"suscripcion": "suscripción (límite de 5 h)",
                    "aws": "créditos de AWS (Bedrock)",
                    "gcp": "créditos de GCP (Vertex)"}[argumentos.paga]
        elif clase == "codex":
            quien = f"Codex / {descripcion.get('modelo') or 'modelo por defecto'}"
            paga = "suscripción de ChatGPT"
        elif clase == "harness":
            quien = f"DeepSeek Harness / perfil {descripcion.get('perfil')}"
            paga = "clave de API del proveedor"
        else:
            quien = f"{descripcion.get('proveedor')} / {descripcion.get('modelo')}"
            paga = "clave de API del proveedor"
        atiende = "todo el departamento" if tipo == "*" else f"tipo «{tipo}»"
        print(f"  agente      {quien} — {atiende}, paga {paga}")
    if argumentos.directorio_cuenta:
        print(f"  cuenta      {argumentos.directorio_cuenta}")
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
