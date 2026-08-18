"""Pruebas de lectura de la propuesta del agente.

El agente devuelve un JSON cuyo campo `contenido` trae el archivo entero. Si
ese archivo es un README —el caso más común— adentro vienen cercos de código.
Lo que se lee tiene que ser el JSON de afuera, nunca lo que haya adentro del
archivo.
"""

from __future__ import annotations

import json

import pytest

from nucleo.orquestacion.adaptador_modelo_directo import (
    AdaptadorModeloDirecto,
    ErrorDeAgente,
)

VALLA = "`" * 3


def test_lee_un_json_pelado():
    datos = AdaptadorModeloDirecto._leer_json('{"resumen": "listo", "archivos": []}')
    assert datos["resumen"] == "listo"


def test_lee_un_json_envuelto_en_cercos():
    """El modelo a veces envuelve la respuesta entera, aunque se le pida que no."""
    texto = f"{VALLA}json\n{{\"resumen\": \"listo\", \"archivos\": []}}\n{VALLA}"
    assert AdaptadorModeloDirecto._leer_json(texto)["resumen"] == "listo"


def test_el_archivo_propuesto_puede_traer_cercos_adentro():
    """Un README con un bloque de comandos no puede romper la lectura.

    Este es el caso que hacía fallar todos los trabajos de documentación: la
    respuesta era JSON válido, pero el contenido del README traía sus propios
    cercos y se leían esos en vez del JSON de afuera.
    """
    contenido = (
        "# Fabrica de Agentes\n\n"
        "Se corre asi:\n\n"
        f"{VALLA}bash\npip install -r requirements.txt\n{VALLA}\n"
    )
    respuesta = json.dumps(
        {"resumen": "Escribi el README", "archivos": [{"ruta": "README.md", "contenido": contenido}]},
        ensure_ascii=False,
    )

    datos = AdaptadorModeloDirecto._leer_json(respuesta)

    assert datos["resumen"] == "Escribi el README"
    assert datos["archivos"][0]["ruta"] == "README.md"
    assert datos["archivos"][0]["contenido"] == contenido


def test_el_archivo_con_cercos_tambien_se_lee_si_el_modelo_envuelve_todo():
    """Los dos problemas a la vez: envoltorio afuera y cercos adentro."""
    contenido = f"# Titulo\n\n{VALLA}bash\nls\n{VALLA}\n"
    interno = json.dumps(
        {"resumen": "ok", "archivos": [{"ruta": "README.md", "contenido": contenido}]},
        ensure_ascii=False,
    )
    texto = f"{VALLA}json\n{interno}\n{VALLA}"

    datos = AdaptadorModeloDirecto._leer_json(texto)

    assert datos["archivos"][0]["contenido"] == contenido


def test_texto_de_cortesia_alrededor_del_json():
    texto = 'Claro, aca va:\n{"resumen": "listo", "archivos": []}\nEspero que sirva.'
    assert AdaptadorModeloDirecto._leer_json(texto)["resumen"] == "listo"


def test_sin_json_falla_con_motivo():
    with pytest.raises(ErrorDeAgente, match="JSON legible"):
        AdaptadorModeloDirecto._leer_json("No pude hacer el trabajo, perdon.")


def test_un_json_que_no_es_objeto_falla():
    with pytest.raises(ErrorDeAgente, match="no es un objeto"):
        AdaptadorModeloDirecto._leer_json("[1, 2, 3]")


# ── Consumo medible ───────────────────────────────────────────────────────

def test_el_consumo_reporta_proveedor_modelo_y_tokens():
    from nucleo.proveedores.adaptador_proveedor import Respuesta

    salida = Respuesta(
        texto="listo", modelo="llama-3.3-70b-versatile", proveedor="groq",
        tokens_entrada=120, tokens_salida=45,
    )
    consumo = AdaptadorModeloDirecto._consumo(salida)
    assert consumo["proveedor"] == "groq"
    assert consumo["modelo"] == "llama-3.3-70b-versatile"
    assert consumo["tokens_entrada"] == 120
    assert consumo["tokens_salida"] == 45
    assert consumo["costo_usd"] == 0.0  # sin tabla de precios


def test_el_consumo_sin_una_respuesta_completa_no_rompe():
    consumo = AdaptadorModeloDirecto._consumo(object())
    assert consumo["tokens_entrada"] == 0
    assert consumo["tokens_salida"] == 0
    assert consumo["modelo"] is None
    assert consumo["proveedor"] is None
