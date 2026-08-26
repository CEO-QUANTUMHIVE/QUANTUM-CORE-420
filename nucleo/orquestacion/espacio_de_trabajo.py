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

RAMAS_PROHIBIDAS = frozenset({"main", "master"})
CARPETA_DE_ESPACIOS = "quantumcore-espacios"
TIEMPO_LIMITE_GIT = 120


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

    existe = bool(_git(raiz, "branch", "--list", rama).strip())
    if existe:
        _git(raiz, "worktree", "add", str(destino), rama)
    else:
        _git(raiz, "worktree", "add", "-b", rama, str(destino))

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
