from nucleo.orquestacion.procesador_de_fondo import ProcesadorDeFondo


class RepositorioFalso:
    def procesar_ciclo_fondo(self):
        return {
            "reservas_vencidas": 1,
            "trabajos_recuperados_o_fallidos": 1,
            "aprobaciones_vencidas": 0,
            "trabajos_de_nodos_revocados": 0,
            "eventos_en_cuarentena": 0,
            "procesado_en": "2026-08-10T00:00:00Z",
        }


def test_un_ciclo_es_unitario_y_devuelve_metricas():
    resultado = ProcesadorDeFondo(RepositorioFalso()).ejecutar_un_ciclo()
    assert resultado["reservas_vencidas"] == 1
    assert resultado["trabajos_recuperados_o_fallidos"] == 1
