"""Pruebas del registro de costo al entregar un trabajo.

Esto verifica la capa de pegado del CEO: que al entregar se llame a
`registrar_costo` con el trabajo, los tokens y el modelo correctos, y con una
clave de idempotencia por trabajo. No verifica la base —el comportamiento de
`registrar_costo`/`excede_limite` se valida contra la base real, no acá—.
"""

from unittest.mock import MagicMock, patch

from herramientas.ceo_departamental import ClienteDeControlPostgres


class _Cursor:
    def __init__(self):
        self.consultas: list[tuple[str, tuple]] = []
        self.fila = (True,)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, consulta, parametros):
        self.consultas.append((consulta, parametros))

    def fetchone(self):
        return self.fila


class _Conexion:
    def __init__(self):
        self.cursor_obj = _Cursor()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return self.cursor_obj

    def commit(self):
        pass


def cliente_con_conexion():
    cliente = ClienteDeControlPostgres({}, "dept-1", "repo-1", "agente-1")
    conexion = _Conexion()
    return cliente, conexion


def resultado_con_consumo():
    return {
        "resultado": {
            "agente": "modelo-directo",
            "costo_usd": 0.0,
            "tokens_entrada": 120,
            "tokens_salida": 45,
            "modelo": "gpt-4o",
            "proveedor": "openai",
            "segundos": 7,
        }
    }


def test_registra_el_costo_con_idempotencia_por_trabajo():
    cliente, conexion = cliente_con_conexion()
    with patch("psycopg.connect", return_value=conexion):
        cliente._registrar_costo("t-1", resultado_con_consumo())

    consulta, parametros = conexion.cursor_obj.consultas[-1]
    assert "registrar_costo" in consulta
    assert parametros[0] == "dept-1"          # departamento_id
    assert parametros[1] == "t-1"             # trabajo_id
    assert parametros[5] == "gpt-4o"          # modelo
    assert parametros[6] == 0.0               # importe
    assert parametros[7] == 120               # tokens_entrada
    assert parametros[8] == 45                # tokens_salida
    assert parametros[9] == 7                 # segundos
    assert parametros[-2] == "trabajo:t-1:entrega"  # clave_idempotencia


def test_los_tokens_faltantes_se_registran_en_cero():
    cliente, conexion = cliente_con_conexion()
    with patch("psycopg.connect", return_value=conexion):
        cliente._registrar_costo("t-1", {"resultado": {"costo_usd": 0.0}})

    _, parametros = conexion.cursor_obj.consultas[-1]
    assert parametros[7] == 0
    assert parametros[8] == 0


def test_la_consulta_castea_los_tipos_que_exige_la_firma():
    """Sin castear, Postgres no encuentra la función y el gasto no se mide.

    `registrar_costo` declara `uuid`, `numeric`, `bigint` e `integer`. psycopg
    manda `unknown` para los textos, `double precision` para el float y
    `smallint` para los enteros chicos, y la resolución de sobrecarga falla con
    `UndefinedFunction`. Como el registro no levanta —y no debe, un trabajo
    entregado no se arriesga por una métrica— el fallo era mudo: la tabla
    `costos` quedaba vacía sin que nadie se enterara.
    """
    cliente, conexion = cliente_con_conexion()
    with patch("psycopg.connect", return_value=conexion):
        cliente._registrar_costo("t-1", resultado_con_consumo())

    consulta, _ = conexion.cursor_obj.consultas[-1]
    for tipo in ("::uuid", "::numeric", "::bigint", "::integer", "::text", "::jsonb"):
        assert tipo in consulta, f"la consulta no castea a {tipo}"


def test_una_falla_de_registro_no_levanta():
    """Medir el gasto no puede arriesgar un trabajo ya entregado."""
    cliente, conexion = cliente_con_conexion()
    conexion.cursor_obj.execute = MagicMock(side_effect=RuntimeError("base rota"))
    with patch("psycopg.connect", return_value=conexion):
        cliente._registrar_costo("t-1", resultado_con_consumo())
