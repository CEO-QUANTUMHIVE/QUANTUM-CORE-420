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
