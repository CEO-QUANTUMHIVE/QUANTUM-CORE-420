"""La capacidad y el tipo de trabajo son dos ejes distintos.

`politicas_enrutamiento` tiene las dos columnas y `seleccionar_proveedor` las
usa distinto: `capacidad` se compara exacto y `tipo_trabajo` admite el comodín
`'*'`. El enrutador mandaba `tipo_trabajo` en los dos lugares, así que una
conversación —que va con `tipo_trabajo='*'`— preguntaba por `capacidad='*'`.

El CHECK de la tabla no admite `'*'` como capacidad, con lo cual esa consulta
no podía coincidir con ninguna política **nunca**: el chat caía siempre a la
lista fija del código, aunque hubiera reglas cargadas.

`capacidad` es qué se necesita saber hacer —conversar, programar—; el tipo de
trabajo es cuánto pesa.
"""

from unittest.mock import MagicMock, patch

from nucleo.proveedores.enrutador import CAPACIDAD_POR_DEFECTO, EnrutadorDeProveedores
from nucleo.proveedores.registro import RegistroDeProveedores

DEPARTAMENTO = "11111111-1111-4111-8111-111111111111"


def enrutador_con_base():
    registro = RegistroDeProveedores({"GROQ_API_KEY": "clave"})
    return EnrutadorDeProveedores(registro, conexion_db={"host": "x"})


def consulta_hecha(cursor):
    """Los parámetros con los que se llamó a seleccionar_proveedor."""
    return cursor.execute.call_args[0][1]


def base_que_no_devuelve_nada():
    cursor = MagicMock()
    cursor.fetchone.return_value = None
    cursor.__enter__ = lambda s: cursor
    cursor.__exit__ = lambda *a: False
    conexion = MagicMock()
    conexion.cursor.return_value = cursor
    conexion.__enter__ = lambda s: conexion
    conexion.__exit__ = lambda *a: False
    return conexion, cursor


def test_la_capacidad_por_defecto_es_valida_para_el_check_de_la_tabla():
    """El CHECK pide minúsculas y guiones: `'*'` no entra."""
    import re
    assert re.match(r"^[a-z0-9]+(?:[._-][a-z0-9]+)*$", CAPACIDAD_POR_DEFECTO)


def test_una_conversacion_pregunta_por_capacidad_no_por_comodin():
    conexion, cursor = base_que_no_devuelve_nada()
    with patch("psycopg.connect", return_value=conexion):
        enrutador_con_base().elegir(departamento_id=DEPARTAMENTO)

    capacidad, tipo = consulta_hecha(cursor)[1], consulta_hecha(cursor)[2]
    assert capacidad == CAPACIDAD_POR_DEFECTO
    assert tipo == "*"


def test_la_capacidad_y_el_tipo_viajan_por_separado():
    conexion, cursor = base_que_no_devuelve_nada()
    with patch("psycopg.connect", return_value=conexion):
        enrutador_con_base().elegir(
            departamento_id=DEPARTAMENTO, capacidad="programar", tipo_trabajo="pesado"
        )

    parametros = consulta_hecha(cursor)
    assert parametros[1] == "programar"
    assert parametros[2] == "pesado"


def test_el_departamento_y_el_costo_siguen_donde_estaban():
    conexion, cursor = base_que_no_devuelve_nada()
    with patch("psycopg.connect", return_value=conexion):
        enrutador_con_base().elegir(
            departamento_id=DEPARTAMENTO, capacidad="programar",
            tipo_trabajo="liviano", costo_estimado=1.5,
        )

    parametros = consulta_hecha(cursor)
    assert parametros[0] == DEPARTAMENTO
    assert parametros[3] == 1.5


def test_sin_politica_aplicable_sigue_cayendo_a_la_preferencia():
    conexion, _ = base_que_no_devuelve_nada()
    with patch("psycopg.connect", return_value=conexion):
        eleccion = enrutador_con_base().elegir(departamento_id=DEPARTAMENTO)
    assert eleccion.proveedor == "groq"
