# QuantumCore

Orquestación, memoria unificada y enrutamiento de proveedores para QuantumHive.

## Regla dura: primero el grafo, después los archivos

**Antes de abrir un archivo para buscar algo, consultá Graphify.** Barrer el
repositorio a mano quema el contexto del usuario y es dinero suyo.

```bash
graphify query "lo que estás buscando"
graphify explain "NombreDeAlgo"
graphify path "UnaCosa" "OtraCosa"
graphify update          # después de cambiar código
```

El grafo está construido y vive en `graphify-out/`. Recién cuando te dice
dónde está la cosa, abrís ese archivo.

Excepciones, sólo dos: ya sabés la ruta exacta, o el grafo no cubre lo que
buscás. En el segundo caso corré `graphify update`, no busques a mano.

## Leé esto antes de tocar nada

| Documento | Qué te ahorra |
|---|---|
| `documentacion/ERRORES_Y_TRAMPAS.md` | Errores ya cometidos acá y la regla que salió de cada uno |
| `documentacion/ESTADO_ACTUAL_Y_CONTINUIDAD.md` | Qué está hecho de verdad y qué está a medias |
| `documentacion/planes/PLAN_OPERATIVO.md` | Qué falta y en qué orden |
| `AGENTS.md` | Fronteras del repositorio y reglas de calidad |

## Reglas del proyecto

- Todo nombre propio, carpeta, función y documento **en español**.
- No se modifica `main`. Se trabaja en ramas con el prefijo autorizado.
- Toda migración lleva su retroceso en `supabase/retrocesos/`.
- No se imprimen ni se suben secretos.
- **No se llama «operativo» a algo sin haber corrido el recorrido real.**
  Verificar contra código y servicios de verdad antes de afirmar estado.
- Actualizar Graphify antes de confirmar cambios.
- Nunca borrar archivos o carpetas sin una orden explícita del usuario.

## Comandos que vas a necesitar

```bash
python herramientas/iniciar_panel.py                    # panel local
python -m pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py -q
cd interfaz && npm test                                  # build + pruebas del panel
python herramientas/aplicar_migracion.py <nombre>        # migración remota
python herramientas/validar_memoria_remota.py <depto>    # circuito de memoria
python herramientas/ceo_departamental.py <depto> <ruta>  # levantar un CEO
```
