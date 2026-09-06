"""Un directorio propio por trabajo, sobre el mismo repositorio.

Con un trabajo por vez alcanzaba con hacer `git checkout` en el directorio
del departamento. Desde que un plan se desglosa en varias tareas hay varios
agentes escribiendo a la vez, y `checkout` cambia el árbol para todos: el
segundo encuentra los archivos del primero, o se los pisa. Es el fallo
clásico de los sistemas multiagente y no da error — da un resultado sucio.

`git worktree` resuelve exactamente eso: cada rama recibe su propio
directorio de trabajo respaldado por el mismo repositorio. Los commits van a
la misma base de objetos, así que la rama y su historial siguen estando
donde siempre; lo único separado es el árbol de archivos.

Los espacios viven en el temporal del sistema, no adentro del repositorio
del departamento: no queremos ensuciarle el árbol ni obligarlo a cambiar su
`.gitignore`. Se retiran al terminar, y el trabajo hecho no se va con ellos
porque el commit ya quedó en el repositorio.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

RAMAS_PROHIBIDAS = frozenset({"main", "master"})
CARPETA_DE_ESPACIOS = "quantumcore-espacios"
TIEMPO_LIMITE_GIT = 120

# Rutas que un worktree ensucia solo, sin que el agente las toque. El watcher
# de Graphify regenera `graphify-out/` en cuanto cambia cualquier archivo, así
# que el árbol nunca queda limpio aunque el agente no haya escrito una línea.
# Contarlas como trabajo hizo que un CEO cerrara como COMPLETADO un arreglo que
# nunca ocurrió; arrastrarlas al commit generó conflictos al reintegrar. El
# grafo de verdad se reconstruye en el repositorio principal, no en el worktree.
RUIDO_QUE_NO_ES_TRABAJO = ("graphify-out", ".worktrees")


class ErrorDeEspacio(RuntimeError):
    """No se pudo preparar un espacio de trabajo aislado."""


def _git(raiz: Path, *argumentos: str) -> str:
    """Corre git sin pasar por un shell y devuelve su salida."""
    try:
        proceso = subprocess.run(
            ["git", "-C", str(raiz), *argumentos],
            capture_output=True, text=True, timeout=TIEMPO_LIMITE_GIT,
        )
    except FileNotFoundError as error:
        raise ErrorDeEspacio("no se encontró git en el sistema") from error
    except subprocess.TimeoutExpired as error:
        raise ErrorDeEspacio(f"git {argumentos[0]} no terminó a tiempo") from error

    if proceso.returncode != 0:
        detalle = (proceso.stderr or proceso.stdout or "").strip()[:400]
        raise ErrorDeEspacio(f"git {argumentos[0]} falló: {detalle}")
    return proceso.stdout.strip()


def ruta_de_espacio(raiz: Path | str, rama: str) -> Path:
    """Dónde vive el espacio de esa rama para ese repositorio.

    La ruta sale de una huella del par, no del nombre de la rama: los nombres
    traen barras y caracteres que no siempre sobreviven a un sistema de
    archivos, y dos repositorios pueden tener ramas que se llaman igual.
    """
    huella = hashlib.sha256(
        f"{Path(raiz).resolve()}\n{rama}".encode("utf-8")
    ).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / CARPETA_DE_ESPACIOS / huella


@contextmanager
def espacio_para_rama(
    raiz: Path | str, rama: str, conservar: bool = False,
) -> Iterator[Path]:
    """Entrega un directorio propio para trabajar `rama`, y lo retira al salir.

    Args:
        raiz: repositorio del departamento.
        rama: rama de trabajo. `main` y `master` se rechazan.
        conservar: dejar el espacio en pie al salir. Sirve para entrar a
            mirar qué quedó cuando un trabajo falló.

    El espacio se retira aunque el trabajo levante: un directorio colgado
    bloquea el siguiente intento sobre la misma rama.
    """
    raiz = Path(raiz).resolve()

    if rama.strip().lower() in RAMAS_PROHIBIDAS:
        raise ErrorDeEspacio(
            f"«{rama}» no se toca: los agentes trabajan en ramas propias"
        )
    if not (raiz / ".git").exists():
        raise ErrorDeEspacio(f"«{raiz}» no es un repositorio Git")

    destino = ruta_de_espacio(raiz, rama)
    destino.parent.mkdir(parents=True, exist_ok=True)

    # Un espacio de una corrida anterior que quedó colgado —la máquina se
    # apagó, el proceso murió— impediría crear este. Se limpia antes.
    if destino.exists():
        _retirar(raiz, destino)

    # Los ganchos quedan apagados a propósito. `git worktree add` dispara
    # `post-checkout`, y en este repositorio ese gancho reconstruye el grafo
    # de Graphify entero: medido, 25 s con la máquina libre y más de 120 s
    # -el límite de acá- con un agente trabajando al lado. Un espacio de
    # trabajo es infraestructura, no un checkout de Sergio: el grafo se
    # actualiza una vez al confirmar, no una vez por cada worktree que abre
    # un CEO. Sin esto, delegar sobre este repositorio fallaba siempre.
    sin_ganchos = ("-c", "core.hooksPath=/dev/null")
    existe = bool(_git(raiz, "branch", "--list", rama).strip())
    if existe:
        _git(raiz, *sin_ganchos, "worktree", "add", str(destino), rama)
    else:
        _git(raiz, *sin_ganchos, "worktree", "add", "-b", rama, str(destino))

    try:
        yield destino
    finally:
        if not conservar:
            _retirar(raiz, destino)


def _retirar(raiz: Path, destino: Path) -> None:
    """Saca el espacio y su registro, sin arriesgar el trabajo ya confirmado.

    Nunca levanta: esto corre en un `finally`, y perder el error real de un
    trabajo por no poder borrar un directorio sería el peor cambio posible.
    """
    try:
        _git(raiz, "worktree", "remove", "--force", str(destino))
    except ErrorDeEspacio:
        # Puede que el registro esté sano y el directorio no, o al revés.
        shutil.rmtree(destino, ignore_errors=True)
        try:
            _git(raiz, "worktree", "prune")
        except ErrorDeEspacio:
            pass


def confirmar_lo_que_haya(
    espacio: Path | str,
    mensaje: str,
    autor: tuple[str, str],
    ruido: tuple[str, ...] = RUIDO_QUE_NO_ES_TRABAJO,
) -> str | None:
    """Confirma lo que el agente haya dejado escrito. Devuelve la huella.

    Los agentes de CLI escriben los archivos ellos mismos: a diferencia de
    `AdaptadorModeloDirecto`, nadie sabe de antemano qué rutas van a tocar.
    Por eso acá se confirma lo que aparezca, en vez de una lista declarada.

    Devuelve `None` si el agente no escribió nada. No se hace un commit vacío
    a propósito: un commit sin cambios hace pasar por trabajo hecho algo que
    no se hizo, y esa es exactamente la clase de mentira que este repositorio
    ya pagó cara.

    `ruido` son rutas que el worktree ensucia solo -Graphify regenerándose- y
    que no cuentan como trabajo: si es lo único que cambió, se devuelve `None`
    igual que si el árbol estuviera limpio, y nunca se arrastran al commit.
    """
    espacio = Path(espacio)
    exclusiones = [f":(exclude){ruta}" for ruta in ruido]
    alcance = [".", *exclusiones]

    # El trabajo de verdad es lo que cambió por fuera del ruido. Si no hay
    # nada, el agente no escribió: da igual que el grafo se haya regenerado.
    if not _git(espacio, "status", "--porcelain", "--", *alcance):
        return None

    # Git para Windows no aplica de forma consistente los pathspec de exclusión
    # al hacer ``add`` cuando la misma ruta también está ignorada. Agregamos el
    # árbol y retiramos del índice el ruido de infraestructura; los archivos no
    # se borran ni se revierten.
    _git(espacio, "add", "-A", "--", ".")
    for ruta in ruido:
        _git(espacio, "reset", "-q", "HEAD", "--", ruta)
    nombre, correo = autor
    asunto = (mensaje.strip().splitlines() or ["Trabajo del agente"])[0][:72]
    _git(
        espacio,
        "-c", f"user.name={nombre}",
        "-c", f"user.email={correo}",
        "commit", "-m", asunto,
    )
    return _git(espacio, "rev-parse", "--short", "HEAD")


def huella_actual(espacio: Path | str, corta: bool = False) -> str:
    """Devuelve el commit actual para detectar commits hechos por el agente."""
    formato = "--short" if corta else "--verify"
    return _git(Path(espacio), "rev-parse", formato, "HEAD")


def confirmar_o_reconocer_commit(
    espacio: Path | str,
    cabeza_inicial: str,
    mensaje: str,
    autor: tuple[str, str],
) -> str | None:
    """Confirma cambios sueltos o reconoce un commit nuevo del propio agente.

    Algunas CLI dejan archivos para que QuantumCore los confirme y otras hacen
    el commit por su cuenta. Un árbol limpio no significa ``sin_cambios`` si
    ``HEAD`` avanzó durante la ejecución.
    """
    huella = confirmar_lo_que_haya(espacio, mensaje, autor)
    if huella is not None:
        return huella

    cabeza_final = huella_actual(espacio)
    if cabeza_final == cabeza_inicial:
        return None

    # Sólo aceptamos que la rama haya avanzado desde la cabeza entregada. Un
    # reset o un cambio hacia una historia ajena no cuenta como una entrega.
    _git(Path(espacio), "merge-base", "--is-ancestor", cabeza_inicial, cabeza_final)
    return huella_actual(espacio, corta=True)


def rama_del_control(control: dict[str, Any]) -> str:
    """Saca la rama del control, venga suelta o envuelta.

    `EjecutorDeAgente._carga` envuelve el control -`{"control": {...},
    "contenido_no_confiable": ...}`- antes de entregárselo al adaptador. Buscar
    `rama` sólo en la raíz devolvía siempre vacío: el espacio aislado no se
    abría nunca y que el trabajo terminara en su rama dependía de que el
    agente obedeciera la instrucción del prompt. A veces obedecía.
    """
    directa = str(control.get("rama") or "").strip()
    if directa:
        return directa
    adentro = control.get("control")
    if isinstance(adentro, dict):
        return str(adentro.get("rama") or "").strip()
    return ""


def titulo_del_control(control: dict[str, Any], accion: str) -> str:
    """El título del trabajo, para el mensaje del commit. Mismo envoltorio."""
    directo = str(control.get("titulo") or "").strip()
    if directo:
        return directo
    adentro = control.get("control")
    if isinstance(adentro, dict):
        anidado = str(adentro.get("titulo") or "").strip()
        if anidado:
            return anidado
    return accion
