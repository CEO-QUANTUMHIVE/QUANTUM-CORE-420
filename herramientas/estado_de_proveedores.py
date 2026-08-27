"""Qué proveedor anda HOY y con qué modelo. Medido, no leído del catálogo.

Le manda a cada proveedor con credencial una pregunta mínima y reporta si
respondió, con qué latencia y cuántos tokens gastó. Nunca imprime una clave.

    python herramientas/estado_de_proveedores.py

Existe porque el catálogo dice qué *debería* andar, y eso no es lo mismo que
qué anda. El 27/08, con ocho proveedores declarados y credencial cargada en
siete, respondían dos: los demás tenían la sesión vencida, la cuota agotada,
el proyecto bloqueado o el despliegue mal apuntado. Ninguna de esas cosas se
ve leyendo el catálogo; todas se ven mandando una pregunta de veinte tokens.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from herramientas.iniciar_panel import leer_variables
from nucleo.proveedores.adaptador_proveedor import Mensaje
from nucleo.proveedores.registro import RegistroDeProveedores

entorno = {**os.environ, **leer_variables()}
registro = RegistroDeProveedores(entorno)

PREGUNTA = [Mensaje("usuario", "Respondé solamente: OK")]

print(f"{'PROVEEDOR':<14} {'MODELO':<42} {'ESTADO':<10} {'ms':>7}  DETALLE")
print("-" * 100)

for declarado in registro.listar_disponibles():
    codigo = declarado.codigo
    try:
        modelo = registro.modelo_por_defecto(codigo)
    except Exception as error:
        print(f"{codigo:<14} {'-':<42} {'SIN MODELO':<10} {'-':>7}  {str(error)[:40]}")
        continue

    inicio = time.monotonic()
    try:
        adaptador = registro.obtener(codigo)
        # Sin recortar el presupuesto. Un tope chico acá no ahorra nada
        # -la pregunta es de veinte tokens- y en cambio hace fallar en
        # falso: los modelos con razonamiento lo gastan pensando y
        # devuelven texto vacío. Pasó con gemini-vps, que figuró roto
        # estando sano. Se usa el mismo valor por defecto que el
        # enrutador para que la medición se parezca al uso real.
        respuesta = adaptador.conversar(PREGUNTA, modelo, 0.0, 2048)
        ms = int((time.monotonic() - inicio) * 1000)
        detalle = f"in={respuesta.tokens_entrada} out={respuesta.tokens_salida}"
        print(f"{codigo:<14} {modelo:<42} {'ANDA':<10} {ms:>7}  {detalle}")
    except Exception as error:
        ms = int((time.monotonic() - inicio) * 1000)
        motivo = str(error).replace("\n", " ")[:52]
        print(f"{codigo:<14} {modelo:<42} {'FALLA':<10} {ms:>7}  {motivo}")

print()
print("=== MODELOS DECLARADOS POR PROVEEDOR (catálogo, no probados) ===")
for declarado in registro.listar_disponibles():
    if declarado.modelos:
        print(f"\n{declarado.codigo}:")
        for m in declarado.modelos:
            print(f"    {m}")
