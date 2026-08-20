"""Pruebas de la renovación de reserva y de mirar lo que devuelve la base.

El hilo de continuidad anotó dos huecos: `publicar_rechazo`/`publicar_resultado`
no miraban lo que devolvían las funciones de la base, y `renovar_reserva`
existía pero nadie la llamaba. Acá se cubre el pegado del CEO.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from herramientas.ceo_departamental import ClienteDeControlPostgres
from nucleo.nodo_quantum.nodo import NodoQuantum
from nucleo.nodo_quantum.perfiles import PerfilDeEjecucion, RegistroDePerfiles


def cliente_con_token(trabajo_id: str = "t-1") -> ClienteDeControlPostgres:
    cliente = ClienteDeControlPostgres({}, "dept-1", "repo-1", "agente-1")
    cliente._tokens[trabajo_id] = "token-real"
    return cliente


# ── renovar_reserva ──────────────────────────────────────────────────────

def test_renovar_reserva_llama_a_la_base_con_los_segundos():
    cliente = cliente_con_token()
    cliente._uno = MagicMock(return_value=True)
    assert cliente.renovar_reserva("t-1", 1800) is True
    consulta, parametros = cliente._uno.call_args[0]
    assert "renovar_reserva" in consulta
    assert parametros[0] == "t-1"
    assert parametros[2] == 1800


def test_renovar_reserva_sin_token_no_toca_la_base():
    cliente = ClienteDeControlPostgres({}, "dept-1", "repo-1", "agente-1")
    cliente._uno = MagicMock()
    assert cliente.renovar_reserva("t-1", 1800) is False
    cliente._uno.assert_not_called()


def test_renovar_reserva_que_devuelve_false_no_levanta():
    cliente = cliente_con_token()
    cliente._uno = MagicMock(return_value=False)
    assert cliente.renovar_reserva("t-1", 1800) is False


# ── publicar_rechazo mira el booleano ─────────────────────────────────────

def test_rechazo_que_no_queda_escrito_se_informa(capsys):
    cliente = cliente_con_token()
    cliente._uno = MagicMock(return_value=False)
    cliente.publicar_rechazo({"id": "t-1"}, "motivo")
    assert "NO quedó escrito" in capsys.readouterr().out


def test_rechazo_que_si_queda_escrito_no_avisa(capsys):
    cliente = cliente_con_token()
    cliente._uno = MagicMock(return_value=True)
    cliente.publicar_rechazo({"id": "t-1"}, "motivo")
    assert "NO quedó escrito" not in capsys.readouterr().out


# ── publicar_resultado mira la entrega ────────────────────────────────────

class _Cursor:
    def __init__(self, filas):
        self._filas = list(filas)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, consulta, parametros):
        pass

    def fetchone(self):
        return self._filas.pop(0)


class _Conexion:
    def __init__(self, cursor):
        self._cursor = cursor
        self.commit = MagicMock()
        self.rollback = MagicMock()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return self._cursor


def test_resultado_sin_entrega_levanta():
    cliente = cliente_con_token()
    conexion = _Conexion(_Cursor([("resumen-1",), (None,)]))
    with patch("psycopg.connect", return_value=conexion):
        with pytest.raises(RuntimeError, match="no entregó"):
            cliente.publicar_resultado(
                {"id": "t-1", "titulo": "T", "instruccion_control": {}},
                {"resumen": "r", "evidencias": [], "resultado": {}},
            )
    conexion.commit.assert_not_called()


def test_resultado_con_entrega_commitea():
    cliente = cliente_con_token()
    conexion = _Conexion(_Cursor([("resumen-1",), ("entrega-1",)]))
    with patch("psycopg.connect", return_value=conexion):
        cliente.publicar_resultado(
            {"id": "t-1", "titulo": "T", "instruccion_control": {}},
            {"resumen": "r", "evidencias": [], "resultado": {}},
        )
    conexion.commit.assert_called_once()


# ── el nodo extiende la reserva al validar el perfil ──────────────────────

class _Cliente:
    def __init__(self, trabajo):
        self._trabajo = trabajo
        self.renovaciones = []

    def reclamar(self):
        trabajo, self._trabajo = self._trabajo, None
        return trabajo

    def publicar_rechazo(self, trabajo, motivo):
        pass

    def publicar_resultado(self, trabajo, resultado):
        pass

    def renovar_reserva(self, trabajo_id, segundos):
        self.renovaciones.append((trabajo_id, segundos))
        return True


class _Ejecutor:
    def ejecutar(self, trabajo):
        return {"estado": "ok"}


def _perfil():
    return PerfilDeEjecucion(
        codigo="codigo-controlado@v1",
        repositorio_id="repo-1",
        raiz_permitida=Path("."),
        acciones=frozenset({"probar"}),
        herramientas=frozenset({"pytest"}),
        destinos_red=frozenset(),
        referencias_secretos=frozenset(),
        segundos_maximos=1800,
        costo_maximo=1.0,
    )


def _trabajo():
    return {
        "id": "t-1", "repositorio_id": "repo-1",
        "perfil_ejecucion": "codigo-controlado@v1",
        "alcance": {"segundos_maximos": 60},
        "contenido_no_confiable": {},
    }


def test_el_nodo_extiende_la_reserva_al_duracion_del_perfil():
    cliente = _Cliente(_trabajo())
    nodo = NodoQuantum(cliente, _Ejecutor(), RegistroDePerfiles([_perfil()]))
    nodo.ejecutar_un_ciclo()
    assert cliente.renovaciones == [("t-1", 1800)]
