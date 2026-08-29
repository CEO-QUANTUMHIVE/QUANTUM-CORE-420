from herramientas.certificar_modelos_alibaba import (
    clasificar_estado,
    leer_variable_entorno,
    normalizar_base_url,
    region_del_endpoint,
)


def test_normaliza_base_url_de_workspace() -> None:
    assert (
        normalizar_base_url(" https://workspace.example.com/compatible-mode/v1/ ")
        == "https://workspace.example.com/compatible-mode/v1"
    )


def test_rechaza_url_no_https() -> None:
    try:
        normalizar_base_url("http://example.com/v1")
    except ValueError as error:
        assert "HTTPS" in str(error)
    else:
        raise AssertionError("debió rechazar HTTP")


def test_extrae_region_sin_persistir_el_workspace() -> None:
    assert (
        region_del_endpoint("https://ws-privado.ap-southeast-1.maas.aliyuncs.com/v1")
        == "ap-southeast-1"
    )


def test_clasifica_estados_de_sonda() -> None:
    assert clasificar_estado(200, "respuesta válida") == "listo_chat"
    assert clasificar_estado(429, "rate limit") == "cuota"
    assert clasificar_estado(403, "access denied") == "sin_acceso"
    assert clasificar_estado(404, "not found") == "no_disponible"
    assert clasificar_estado(400, "model only supports image generation") == "no_chat"
    assert clasificar_estado(400, "The voice property is required") == "no_chat"
    assert clasificar_estado(400, "The product is not activated") == "sin_acceso"
    assert clasificar_estado(500, "An internal error has occured") == "degradado"
    assert clasificar_estado(500, "internal") == "error"


def test_lee_variable_citada_con_comentario(tmp_path) -> None:
    archivo = tmp_path / ".env.local"
    archivo.write_text(
        'DASHSCOPE_URL="https://workspace.example.com/v1" # privado\n',
        encoding="utf-8",
    )
    assert (
        leer_variable_entorno(archivo, "DASHSCOPE_URL")
        == "https://workspace.example.com/v1"
    )
