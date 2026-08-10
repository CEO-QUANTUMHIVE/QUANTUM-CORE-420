from math import isclose, sqrt

from nucleo.memoria.embedding_local import DIMENSIONES, MODELO_LOCAL, generar_embedding_local


def similitud(a, b):
    return sum(x * y for x, y in zip(a, b))


def test_embedding_es_local_determinista_y_de_384_dimensiones():
    primero = generar_embedding_local("memoria colectiva quantumcore")
    segundo = generar_embedding_local("memoria colectiva quantumcore")
    assert MODELO_LOCAL == "hash-palabras-384-v1"
    assert len(primero) == DIMENSIONES == 384
    assert primero == segundo
    assert isclose(sqrt(sum(x * x for x in primero)), 1.0)


def test_embedding_vacio_es_vector_cero():
    assert generar_embedding_local("") == (0.0,) * DIMENSIONES


def test_textos_con_palabras_comunes_quedan_mas_cerca():
    base = generar_embedding_local("memoria del departamento web")
    cercana = generar_embedding_local("resumen de memoria web")
    ajena = generar_embedding_local("síntesis de audio neuronal")
    assert similitud(base, cercana) > similitud(base, ajena)
