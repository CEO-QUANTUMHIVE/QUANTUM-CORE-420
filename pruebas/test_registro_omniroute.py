"""OmniRoute como puerta única a los proveedores gratis.

OmniRoute es una pasarela propia —se instala y corre local— que expone **un**
endpoint compatible con OpenAI delante de cientos de proveedores, muchos
gratis. Para QuantumCore es un proveedor más: el registro ya habla ese
dialecto, así que no hace falta seguirle el rastro a noventa proveedores
cuyos modelos gratis rotan cada semana. Esa rotación es justo lo que conviene
delegarle.
"""

import pytest

from nucleo.proveedores.adaptador_compatible_openai import AdaptadorCompatibleOpenAI
from nucleo.proveedores.registro import (
    POR_CODIGO,
    ProveedorNoRegistrado,
    RegistroDeProveedores,
)

URL = "http://127.0.0.1:20128/v1"


def test_esta_declarado_en_el_catalogo():
    assert "omniroute" in POR_CODIGO
    assert POR_CODIGO["omniroute"].dialecto == "compatible_openai"


def test_no_esta_disponible_si_no_se_declaro_la_pasarela():
    """Sin URL no hay pasarela: no se asume que esté corriendo en local."""
    registro = RegistroDeProveedores({})
    assert registro.esta_disponible("omniroute") is False


def test_alcanza_con_la_url_porque_una_pasarela_local_no_pide_clave():
    registro = RegistroDeProveedores({"OMNIROUTE_URL": URL})
    assert registro.esta_disponible("omniroute") is True


def test_arma_el_adaptador_contra_la_url_declarada():
    registro = RegistroDeProveedores({"OMNIROUTE_URL": URL})
    adaptador = registro.obtener("omniroute")
    assert isinstance(adaptador, AdaptadorCompatibleOpenAI)
    assert adaptador.url_base == URL


def test_usa_la_clave_si_la_pasarela_esta_protegida():
    registro = RegistroDeProveedores({"OMNIROUTE_URL": URL, "OMNIROUTE_API_KEY": "secreta"})
    assert registro.obtener("omniroute").clave == "secreta"


def test_el_modelo_por_defecto_sale_del_entorno():
    """Qué modelo gratis conviene cambia seguido: se declara afuera."""
    registro = RegistroDeProveedores({
        "OMNIROUTE_URL": URL,
        "OMNIROUTE_MODELO": "deepseek/deepseek-chat:free",
    })
    assert registro.modelo_por_defecto("omniroute") == "deepseek/deepseek-chat:free"


def test_sin_modelo_declarado_lo_dice_en_vez_de_inventar_uno():
    """El catálogo vivo de OmniRoute rota; adivinar un id da un 404 opaco."""
    registro = RegistroDeProveedores({"OMNIROUTE_URL": URL})
    with pytest.raises(ValueError) as error:
        registro.modelo_por_defecto("omniroute")
    assert "OMNIROUTE_MODELO" in str(error.value)


def test_aparece_entre_los_disponibles_para_el_panel():
    registro = RegistroDeProveedores({"OMNIROUTE_URL": URL})
    assert "omniroute" in [p.codigo for p in registro.listar_disponibles()]


def test_no_pisa_a_los_demas_proveedores():
    registro = RegistroDeProveedores({"OMNIROUTE_URL": URL, "GROQ_API_KEY": "x"})
    codigos = {p.codigo for p in registro.listar_disponibles()}
    assert {"omniroute", "groq"} <= codigos
