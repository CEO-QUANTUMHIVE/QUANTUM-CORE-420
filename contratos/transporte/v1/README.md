# Contrato de transporte v1

Este contrato define el sobre común para eventos en ambos sentidos:

- QuantumCore hacia un departamento o `NodoQuantum`;
- un departamento o `NodoQuantum` hacia QuantumCore.

La Fase 1 fijó y probó el contrato. La Fase 3 implementó el procesador, las
bandejas, la deduplicación, los reintentos, los eventos fallidos y la entrada
HTTPS autenticada para `NodoQuantum`.

## Garantías representadas

- identidad explícita del emisor;
- referencia de credencial, nunca el secreto;
- secuencia y cursor por flujo;
- clave de idempotencia obligatoria;
- correlación, causalidad y trazabilidad;
- versión cerrada `1.0`;
- catálogo inicial de ocho eventos.

El archivo rector es [`sobre_evento.schema.json`](sobre_evento.schema.json).
Los casos ejecutables viven en
[`pruebas/test_contratos_transporte.py`](../../../pruebas/test_contratos_transporte.py).
