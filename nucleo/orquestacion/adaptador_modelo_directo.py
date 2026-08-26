"""Agente que trabaja con una clave de API, sin depender de una CLI instalada.

Los otros adaptadores delegan en un programa de afuera —Claude Code, OpenCode—
que tiene que estar instalado y con sesión abierta en la máquina del nodo. Eso
es una dependencia que se rompe callada: si la sesión venció, el trabajo se
reclama, falla y vuelve a la cola sin que nadie sepa por qué.

Este adaptador no depende de eso. Habla directo con el proveedor de modelos por
el enrutador de `nucleo/proveedores/`, que ya sabe usar las claves del entorno.
Con una sola clave de Groq alcanza para que un departamento tenga CEO.

Qué puede hacer y qué no
------------------------
Puede leer el repositorio, escribir archivos, abrir una rama y confirmar. Es
suficiente para documentar, corregir textos, agregar archivos de configuración
y cambios acotados de código.

**No** ejecuta comandos, no corre pruebas y no navega. Para eso están los
adaptadores de agente de verdad. Este es el piso: el que hace que un
departamento nunca se quede sin nadie que atienda.

Límites que no dependen del modelo
----------------------------------
Lo que el modelo devuelve es una propuesta, no una orden (§17.2). Antes de
tocar el disco se verifica que cada ruta caiga adentro del repositorio, y la
rama se arma acá con el prefijo autorizado: el modelo no elige dónde escribe.
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from nucleo.proveedores.adaptador_proveedor import Mensaje
from nucleo.proveedores.enrutador import EnrutadorDeProveedores

from .espacio_de_trabajo import espacio_para_rama
from .peticion_de_agente import armar_consulta, armar_peticion

RAMAS_PROHIBIDAS = frozenset({"main", "master"})
MAXIMO_ARCHIVOS_LISTADOS = 300
MAXIMO_BYTES_POR_ARCHIVO = 60_000

CARPETAS_IGNORADAS = frozenset({
    ".git", "node_modules", "__pycache__", "dist", ".next", ".venv",
    "venv", ".wrangler", ".vinext", "graphify-out",
})

FORMATO = """
Respondé **sólo** con un objeto JSON, sin texto alrededor y sin cercos de código:

{
  "resumen": "qué hiciste y por qué, en dos o tres líneas",
  "archivos": [
    {"ruta": "ruta/relativa.md", "contenido": "el contenido COMPLETO del archivo"}
  ]
}

Reglas del JSON:
- `archivos` puede estar vacío si no hace falta escribir nada; explicá por qué en `resumen`.
- `contenido` es el archivo entero, no un fragmento ni un parche: se escribe tal cual.
- `ruta` es relativa a la raíz del repositorio. Nunca empieza con «/» ni contiene «..».
- No inventes rutas fuera del repositorio ni toques archivos de configuración de Git.
""".strip()


class ErrorDeAgente(RuntimeError):
    """El agente no pudo trabajar o devolvió algo que no se entiende."""


@dataclass(frozen=True)
class AdaptadorModeloDirecto:
    """Un CEO que trabaja con la clave de API que ya está en el entorno."""

    departamento_id: str
    directorio: str
    prefijo_rama: str
    enrutador: EnrutadorDeProveedores
    proveedor: str | None = None
    modelo: str | None = None
    # El archivo entero viaja adentro del JSON, así que el tope tiene que dar
    # para el contenido completo: si se corta, la respuesta deja de ser JSON
    # válido y el trabajo se pierde entero por unos cientos de tokens.
    maximo_tokens: int = 24_000
    autor: tuple[str, str] = ("QuantumCore", "ceo@quantumhive.com.ar")
    _raiz: Path = field(init=False, default=None, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_raiz", Path(self.directorio).resolve())

    # ── Contrato de departamento ──────────────────────────────────────────

    def describir(self) -> dict[str, Any]:
        eleccion = self.enrutador.elegir(self.proveedor, self.modelo)
        return {
            "departamento_id": self.departamento_id,
            "agente": "modelo-directo",
            "proveedor": eleccion.proveedor,
            "modelo": eleccion.modelo,
            "directorio": str(self._raiz),
            "prefijo_rama": self.prefijo_rama,
            "capacidades": ["describir", "consultar", "accionar"],
            "facturacion": "api",
        }

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        """Lee y responde. No toca el disco."""
        peticion = f"{armar_consulta(recurso, parametros)}\n\n{self._mapa_del_repositorio()}"
        salida = self._preguntar(peticion, "Respondé en texto plano, sin JSON.")
        return {"estado": "completada", "resultado": salida.texto,
                "sesion_id": None, "turnos": 1, **self._consumo(salida)}

    def accionar(self, accion: str, carga: dict[str, Any]) -> dict[str, Any]:
        """Hace el trabajo: escribe archivos y los confirma en una rama."""
        peticion = "\n\n".join([
            armar_peticion(accion, carga, self.prefijo_rama),
            self._mapa_del_repositorio(),
            FORMATO,
        ])

        # El peso del trabajo viaja a la política de enrutamiento: es lo que
        # deja mandar lo liviano a un modelo gratis y lo pesado a uno capaz.
        control = carga.get("control") or {}
        tipo = str(carga.get("tipo_trabajo") or control.get("tipo_trabajo") or "*")

        salida = self._preguntar(peticion, FORMATO, capacidad="programar", tipo_trabajo=tipo)
        propuesta = self._leer_json(salida.texto)

        archivos = self._validar_archivos(propuesta.get("archivos") or [])
        relato = str(propuesta.get("resumen") or "").strip()

        if not archivos:
            # No es un error: puede que no hubiera nada que escribir. Pero
            # tampoco es una entrega, así que se dice tal cual.
            return {"estado": "completada", "resultado":
                    relato or "El agente no propuso ningún cambio.",
                    "sesion_id": None, "turnos": 1, **self._consumo(salida)}

        rama = self._nombre_de_rama(accion, carga)
        commit = self._escribir_y_confirmar(rama, archivos, relato or accion)

        detalle = "\n".join(f"- {ruta}" for ruta, _ in archivos)
        return {
            "estado": "completada",
            "resultado": f"{relato}\n\nRama {rama}, commit {commit}.\nArchivos:\n{detalle}",
            "sesion_id": None,
            "turnos": 1,
            "rama": rama,
            "commit": commit,
            **self._consumo(salida),
        }

    # ── Interno ───────────────────────────────────────────────────────────

    @staticmethod
    def _consumo(salida: Any) -> dict[str, Any]:
        """Lo que se sabe del consumo real, para poder registrarlo en `costos`.

        No hay tabla de precios, así que `costo_usd` sigue en 0: lo medible acá
        son los tokens, el proveedor y el modelo. `registrar_costo` los acepta
        tal cual y `excede_limite` frena por tokens cuando hay un tope.
        """
        return {
            "costo_usd": 0.0,
            "proveedor": getattr(salida, "proveedor", None),
            "modelo": getattr(salida, "modelo", None),
            "tokens_entrada": int(getattr(salida, "tokens_entrada", 0) or 0),
            "tokens_salida": int(getattr(salida, "tokens_salida", 0) or 0),
        }

    def _preguntar(
        self, peticion: str, sistema: str,
        capacidad: str = "conversar", tipo_trabajo: str = "*",
    ):
        mensajes = [
            Mensaje(rol="sistema", contenido=(
                "Sos un agente de código de QuantumCore trabajando dentro de un "
                "repositorio. Sos preciso y no inventás. " + sistema)),
            Mensaje(rol="usuario", contenido=peticion),
        ]
        try:
            resultado = self.enrutador.conversar(
                mensajes, self.proveedor, self.modelo,
                temperatura=0.2, maximo_tokens=self.maximo_tokens,
                departamento_id=self.departamento_id,
                capacidad=capacidad,
                tipo_trabajo=tipo_trabajo,
            )
        except Exception as error:
            raise ErrorDeAgente(f"ningún proveedor respondió: {error}") from error
        return resultado.respuesta

    def _mapa_del_repositorio(self) -> str:
        """Qué hay en el repositorio, para que el modelo no escriba a ciegas."""
        lineas = ["## Archivos del repositorio"]
        cuantos = 0
        for ruta in sorted(self._raiz.rglob("*")):
            if cuantos >= MAXIMO_ARCHIVOS_LISTADOS:
                lineas.append("… (lista recortada)")
                break
            if not ruta.is_file():
                continue
            relativa = ruta.relative_to(self._raiz)
            if any(parte in CARPETAS_IGNORADAS for parte in relativa.parts):
                continue
            lineas.append(f"- {relativa.as_posix()} ({ruta.stat().st_size} bytes)")
            cuantos += 1

        # El README da el tono del repositorio; si existe, va entero.
        readme = self._raiz / "README.md"
        if readme.is_file() and readme.stat().st_size <= MAXIMO_BYTES_POR_ARCHIVO:
            lineas += ["", "## README.md actual", "```",
                       readme.read_text(encoding="utf-8", errors="replace"), "```"]
        return "\n".join(lineas)

    @staticmethod
    def _leer_json(texto: str) -> dict[str, Any]:
        """Saca el objeto JSON de la respuesta, con o sin cercos de código.

        Se prueba primero el texto tal cual, porque la respuesta correcta ya
        es JSON. Antes se buscaba un cerco de código **antes** de intentar
        leerlo, y el contenido de los archivos propuestos casi siempre trae
        sus propios cercos: en un README con un bloque de comandos, lo que se
        leía era ese bloque en vez del JSON de afuera. La respuesta era
        válida y el trabajo se perdía igual.

        El orden es: tal cual, después sin el envoltorio —sólo si envuelve la
        respuesta **entera**—, y por último de la primera llave a la última,
        para el modelo que saluda antes de contestar.
        """
        limpio = texto.strip()
        intentos = [limpio]

        envoltorio = re.match(r"^`{3}(?:json)?\s*(.*?)\s*`{3}$", limpio, re.DOTALL)
        if envoltorio:
            intentos.append(envoltorio.group(1).strip())

        inicio, fin = limpio.find("{"), limpio.rfind("}")
        if inicio >= 0 and fin > inicio:
            intentos.append(limpio[inicio:fin + 1])

        for intento in intentos:
            try:
                datos = json.loads(intento)
            except json.JSONDecodeError:
                continue
            if not isinstance(datos, dict):
                raise ErrorDeAgente("el agente devolvió algo que no es un objeto")
            return datos

        raise ErrorDeAgente(f"el agente no devolvió JSON legible: {texto[:300]}")

    def _validar_archivos(self, crudos: Any) -> list[tuple[str, str]]:
        """Cada ruta tiene que caer adentro del repositorio. Sin excepciones."""
        if not isinstance(crudos, list):
            raise ErrorDeAgente("«archivos» no es una lista")

        validados: list[tuple[str, str]] = []
        for pieza in crudos:
            if not isinstance(pieza, dict):
                raise ErrorDeAgente("un elemento de «archivos» no es un objeto")
            ruta = str(pieza.get("ruta") or "").strip().replace("\\", "/")
            contenido = pieza.get("contenido")
            if not ruta or not isinstance(contenido, str):
                raise ErrorDeAgente(f"archivo sin ruta o sin contenido: {ruta or '(sin ruta)'}")
            if ruta.startswith("/") or ".." in Path(ruta).parts:
                raise ErrorDeAgente(f"ruta fuera del repositorio: {ruta}")

            destino = (self._raiz / ruta).resolve()
            if not destino.is_relative_to(self._raiz):
                raise ErrorDeAgente(f"ruta fuera del repositorio: {ruta}")
            if ".git" in destino.relative_to(self._raiz).parts:
                raise ErrorDeAgente("no se toca la configuración de Git")

            validados.append((ruta, contenido))
        return validados

    def _nombre_de_rama(self, accion: str, carga: dict[str, Any]) -> str:
        """La rama la arma QuantumCore, no el modelo."""
        semilla = str(carga.get("rama") or accion or "trabajo")
        if semilla.startswith(self.prefijo_rama):
            semilla = semilla[len(self.prefijo_rama):]
        ranura = re.sub(r"[^a-z0-9]+", "-", semilla.lower()).strip("-")[:40] or "trabajo"
        rama = f"{self.prefijo_rama}{ranura}"
        if ranura in RAMAS_PROHIBIDAS or rama in RAMAS_PROHIBIDAS:
            raise ErrorDeAgente(f"rama prohibida: {rama}")
        return rama

    def _git(self, *argumentos: str, directorio: Path | None = None) -> str:
        proceso = subprocess.run(
            ["git", "-C", str(directorio or self._raiz), *argumentos],
            capture_output=True, text=True, timeout=120,
        )
        if proceso.returncode != 0:
            detalle = (proceso.stderr or proceso.stdout or "").strip()[:400]
            raise ErrorDeAgente(f"git {argumentos[0]} falló: {detalle}")
        return proceso.stdout.strip()

    def _escribir_y_confirmar(self, rama: str, archivos: list[tuple[str, str]],
                              mensaje: str) -> str:
        """Escribe y confirma en un espacio propio, no en el árbol compartido.

        Antes esto hacía `checkout` sobre el directorio del departamento. Con
        un trabajo por vez andaba; con un plan de varios pasos corriendo a la
        vez, cada `checkout` le cambia el árbol a los demás y terminan
        pisándose. El espacio aislado es un worktree: directorio propio, misma
        base de objetos, así que el commit queda en el repositorio de siempre.
        """
        with espacio_para_rama(self._raiz, rama) as espacio:
            for ruta, contenido in archivos:
                destino = espacio / ruta
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_text(contenido, encoding="utf-8")

            self._git("add", "--", *[ruta for ruta, _ in archivos], directorio=espacio)

            if not self._git("status", "--porcelain", directorio=espacio):
                raise ErrorDeAgente("el agente escribió lo mismo que ya estaba")

            nombre, correo = self.autor
            self._git("-c", f"user.name={nombre}", "-c", f"user.email={correo}",
                      "commit", "-m", mensaje.splitlines()[0][:72], directorio=espacio)
            return self._git("rev-parse", "--short", "HEAD", directorio=espacio)
