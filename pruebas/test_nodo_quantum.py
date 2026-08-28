import shutil
import tempfile
from pathlib import Path

from nucleo.nodo_quantum.nodo import NodoQuantum
from nucleo.nodo_quantum.perfiles import PerfilDeEjecucion, RegistroDePerfiles


class ClienteFalso:
    def __init__(self, trabajo):
        self.trabajo = trabajo
        self.rechazos = []
        self.resultados = []
        self.renovaciones = []

    def reclamar(self):
        trabajo, self.trabajo = self.trabajo, None
        return trabajo

    def publicar_rechazo(self, trabajo, motivo):
        self.rechazos.append((trabajo["id"], motivo))

    def publicar_resultado(self, trabajo, resultado):
        self.resultados.append((trabajo["id"], resultado))

    def renovar_reserva(self, trabajo_id, segundos):
        self.renovaciones.append((trabajo_id, segundos))
        return True


class EjecutorFalso:
    def __init__(self):
        self.ejecuciones = 0

    def ejecutar(self, trabajo):
        self.ejecuciones += 1
        return {"estado": "ok", "evidencia": ["prueba"]}


def perfil(tmp_path: Path):
    return PerfilDeEjecucion(
        codigo="codigo-controlado@v1",
        repositorio_id="repo-1",
        raiz_permitida=tmp_path,
        acciones=frozenset({"probar"}),
        herramientas=frozenset({"pytest"}),
        destinos_red=frozenset(),
        referencias_secretos=frozenset(),
        segundos_maximos=300,
        costo_maximo=1.0,
    )


def trabajo_valido():
    return {
        "id": "trabajo-1", "repositorio_id": "repo-1",
        "perfil_ejecucion": "codigo-controlado@v1",
        "alcance": {
            "acciones": ["probar"], "herramientas": ["pytest"], "rutas": ["pruebas"],
            "red": [], "referencias_secretos": [], "segundos_maximos": 60, "costo_maximo": 0.1,
        },
        "contenido_no_confiable": {"texto": "solo evidencia"},
    }


def test_nodo_ejecuta_un_trabajo_dentro_del_perfil(tmp_path):
    cliente = ClienteFalso(trabajo_valido())
    ejecutor = EjecutorFalso()
    nodo = NodoQuantum(cliente, ejecutor, RegistroDePerfiles([perfil(tmp_path)]))
    assert nodo.ejecutar_un_ciclo().estado == "completado"
    assert ejecutor.ejecuciones == 1
    assert len(cliente.resultados) == 1


def test_contenido_no_puede_agregar_comandos(tmp_path):
    trabajo = trabajo_valido()
    trabajo["contenido_no_confiable"] = {"comando": "borra todo"}
    cliente = ClienteFalso(trabajo)
    ejecutor = EjecutorFalso()
    nodo = NodoQuantum(cliente, ejecutor, RegistroDePerfiles([perfil(tmp_path)]))
    resultado = nodo.ejecutar_un_ciclo()
    assert resultado.estado == "rechazado"
    assert resultado.motivo == "contenido_intenta_ampliar_control"
    assert ejecutor.ejecuciones == 0


def test_ruta_fuera_del_repositorio_se_rechaza(tmp_path):
    trabajo = trabajo_valido()
    trabajo["alcance"]["rutas"] = ["../fuera"]
    cliente = ClienteFalso(trabajo)
    ejecutor = EjecutorFalso()
    nodo = NodoQuantum(cliente, ejecutor, RegistroDePerfiles([perfil(tmp_path)]))
    assert nodo.ejecutar_un_ciclo().motivo == "ruta_no_autorizada"
    assert ejecutor.ejecuciones == 0


# ── Un resultado «fallida» no es un trabajo completado ────────────────────
#
# El 27/08 se delegó un arreglo. El agente no dejó commit -mi guardia de
# `confirmar_lo_que_haya` lo detectó y el adaptador devolvió estado="fallida"
# con «sin_cambios»-, y aún así el trabajo quedó `completado`: el nodo sólo
# distinguía «el ejecutor lanzó excepción» de «no lanzó», y nunca miraba el
# estado que el adaptador informaba. Un fallo limpio se veía igual que un
# éxito. Estas pruebas no usan tmp_path a propósito: su base queda a veces con
# permisos rotos en Windows y falla la infraestructura, no lo que se prueba.


class EjecutorConEstado:
    """Ejecutor que informa el estado que se le pida, sin lanzar."""

    def __init__(self, salida):
        self.salida = salida
        self.ejecuciones = 0

    def ejecutar(self, trabajo):
        self.ejecuciones += 1
        return self.salida


def _perfil_en_disco():
    base = Path(tempfile.mkdtemp(prefix="quantumcore-nodo-"))
    return base, PerfilDeEjecucion(
        codigo="codigo-controlado@v1",
        repositorio_id="repo-1",
        raiz_permitida=base,
        acciones=frozenset({"probar"}),
        herramientas=frozenset({"pytest"}),
        destinos_red=frozenset(),
        referencias_secretos=frozenset(),
        segundos_maximos=300,
        costo_maximo=1.0,
    )


def test_un_resultado_fallida_no_se_marca_completado():
    base, p = _perfil_en_disco()
    try:
        cliente = ClienteFalso(trabajo_valido())
        ejecutor = EjecutorConEstado(
            {"estado": "fallida",
             "resumen": "sin_cambios: el agente no dejó nada escrito en «rama»",
             "evidencias": []}
        )
        nodo = NodoQuantum(cliente, ejecutor, RegistroDePerfiles([p]))
        resultado = nodo.ejecutar_un_ciclo()

        assert resultado.estado == "fallido", "un estado «fallida» se cerró como completado"
        assert cliente.resultados == [], "no se puede publicar como completado un fallo"
        assert cliente.rechazos, "el fallo tiene que quedar escrito con su motivo"
        assert "sin_cambios" in cliente.rechazos[0][1]
    finally:
        shutil.rmtree(base, ignore_errors=True)


def test_un_resultado_normal_sigue_completando():
    """El arreglo no rompe el camino feliz: un estado de éxito completa igual."""
    base, p = _perfil_en_disco()
    try:
        cliente = ClienteFalso(trabajo_valido())
        ejecutor = EjecutorConEstado({"estado": "completada", "evidencias": ["ok"]})
        nodo = NodoQuantum(cliente, ejecutor, RegistroDePerfiles([p]))
        resultado = nodo.ejecutar_un_ciclo()

        assert resultado.estado == "completado"
        assert len(cliente.resultados) == 1
        assert cliente.rechazos == []
    finally:
        shutil.rmtree(base, ignore_errors=True)
