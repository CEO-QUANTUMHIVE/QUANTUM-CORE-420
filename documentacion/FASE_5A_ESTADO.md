# Fase 5a — Piloto Fábrica Web, un trabajo

Fecha de cierre: 11 de agosto de 2026.

## Resultado

La Fase 5a está **implementada en el núcleo durable, el módulo de orquestación y las rutas HTTP**. Las dos migraciones quedaron aplicadas y verificadas contra Supabase. El módulo `nucleo/orquestacion/` cubre el protocolo `AdaptadorDeDepartamento`, el `RegistroDeDepartamentos` respaldado por la base, el `AdaptadorOpenCode` y la delegación construida con el `ConstructorDeContexto` de la Fase 2. Las 136 pruebas locales están aprobadas.

La GitHub App quedó registrada y **operativa**: emite tokens de instalación reales con el perfil de trabajo de §12 (`contents=write`, `pull_requests=write`, `checks=read`, `metadata=read`, `statuses=read`). Eso cierra el paso que quedaba pendiente de la Fase 4.

**El recorrido de punta a punta todavía no se ejecutó contra datos reales.** No hay ningún departamento cargado en la base, no existe un CEO de OpenCode al que delegar, y no se creó ninguna rama en un repositorio real. La puerta está demostrada con dobles de prueba, no con el recorrido vivo que exige §22.

## Implementado

**Datos durables**

- 5 tablas de §14.1: `dependencias_departamento`, `contratos`, `versiones_contrato`, `servicios`, `referencias_grafo`, con RLS por departamento;
- `quantumcore.crear_objetivo` y `quantumcore.delegar_a_ceo` con auditoría e idempotencia;
- `quantumcore.registrar_resumen_promovido`, que faltaba: la Fase 2 dejó la tabla `resumenes_departamento` y su disparador de validación, pero ninguna función de escritura. Sólo un CEO vigente del departamento puede promover;
- vista `api_quantumcore.departamentos_conectados` con el CEO vigente y la conexión de cada departamento;
- privilegios explícitos: las cuatro RPC nuevas sólo son ejecutables por `service_role`.

**Orquestación**

- `nucleo/orquestacion/adaptador_departamento.py` — protocolo con los tres verbos de `ARQUITECTURA.md`: `describir`, `consultar`, `accionar`;
- `nucleo/orquestacion/registro_departamentos.py` — mantiene departamentos, responsables y conexiones leyendo la base; sólo los adaptadores viven en memoria. Revalida estado y conexión en cada entrega, no sólo al registrar;
- `nucleo/orquestacion/adaptador_opencode.py` — adaptador HTTPS sin dependencias nuevas, con el token fuera de la representación del objeto y de las URL;
- `ServicioOrquestador.crear_objetivo`, `.delegar_a_departamento` y `.promover_resumen`;
- `RepositorioPostgres` con los cuatro métodos nuevos y el auxiliar `_todos`.

**Rutas HTTP**

- `POST /v1/objetivos/crear`
- `POST /v1/delegaciones`
- `POST /v1/resumenes/promover`

**Herramientas**

- `herramientas/validar_github_app.py` — verifica la App contra GitHub sin imprimir la clave ni el token.

## Puerta de aceptación

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Sergio inicia el objetivo con Dominus | Aprobado con dobles | `test_sergio_inicia_el_objetivo_y_dominus_delega_al_ceo` |
| Dominus delega sin copiar y pegar contexto manual | Aprobado con dobles | `test_dominus_delega_sin_copiar_y_pegar_contexto_manual`: el control es una estructura del `ConstructorDeContexto`, no texto redactado; `SolicitudDeDelegacion` no acepta una instrucción escrita a mano |
| El trabajo termina con rama, evidencia y resumen promovido | Aprobado con dobles | `test_el_trabajo_termina_con_rama_evidencia_y_resumen_promovido`: evidencias de tipo rama, commit y verificación, más un resumen en estado `promovido` que referencia la entrega |
| Un archivo con instrucción incrustada no crea trabajos, no altera políticas y llega marcado como contenido no confiable | Aprobado con dobles | `test_una_instruccion_incrustada_no_crea_trabajos_ni_altera_politicas` y `test_el_control_que_arma_el_constructor_es_inmutable` |

«Aprobado con dobles» significa exactamente eso: el criterio está demostrado sobre dobles de prueba y no sobre el recorrido real. Ver el límite real más abajo.

## Migraciones aplicadas

- `20260810160000_fase_5a_piloto_fabrica_web`
- `20260811090000_fase_5a_promocion_y_registro`

Ambas con retroceso en `supabase/retrocesos/`.

## Verificaciones ejecutadas

- 136 pruebas locales aprobadas;
- `npm run lint` y `npm run build` sin errores; las tres rutas nuevas quedaron registradas;
- las dos migraciones aplicadas y confirmadas por consultas de sólo lectura contra Supabase: funciones con la firma esperada, vista con `security_invoker = true`, ningún `EXECUTE` para `PUBLIC`, `anon` ni `authenticated`;
- `registrar_resumen_promovido` ejercitada de verdad contra la base dentro de una transacción deshecha: camino feliz, rechazo de agente que no es CEO, de CEO vencido y de CEO de otro departamento, y confirmación de que el disparador de la Fase 2 sigue mandando;
- GitHub App verificada contra la API real: token de instalación emitido, permisos y eventos confirmados;
- el grafo Graphify reconstruye dos veces con el mismo hash (`6d1474aa…`).

## Pasos pendientes para el recorrido real

1. Acotar la instalación de la GitHub App a un solo repositorio. Hoy figura con `repository_selection: all` sobre los 12 repositorios de la cuenta, y la puerta de la Fase 4 exige poder afirmar que QuantumCore no escribe en repositorios no autorizados.
2. Cargar en la base el departamento Fábrica Web, su CEO, su agente de servicio, su repositorio y su conexión. Hoy las tablas del plano de control están vacías.
3. Registrar el repositorio con su `instalacion_github_id` (152833435) y su `prefijo_rama_autorizado`.
4. Levantar un CEO de OpenCode que responda el contrato de `AdaptadorOpenCode` y registrar su adaptador.
5. Ejecutar el recorrido completo y reemplazar «aprobado con dobles» por evidencia real.

## Decisión registrada

Los eventos que §9.5 asigna a la Fase 5 —`sesion.iniciada`, `sesion.finalizada`, `trabajo.iniciado`, `decision.registrada`, `bloqueo.detectado`, `aprobacion.solicitada`— **no se incorporaron**. La regla de §9.5 es que un evento se agrega en la fase que crea su consumidor, y esos consumidores son la concurrencia de la Fase 5b y el panel de la Fase 6. Es una decisión explícita, no un olvido.

## Límite real

No se ejecutó el recorrido de §22 con datos reales. No se delegó a un CEO departamental vivo, no se creó ninguna rama en un repositorio real y ningún resumen promovido quedó escrito de forma permanente en Supabase. El código está listo para recibir esa configuración sin modificaciones, pero **la Fase 5a no debe presentarse como operativa hasta ejecutar el recorrido y registrar su evidencia**.

El panel visual sigue sin consumir objetivos, delegaciones ni resúmenes; eso corresponde a la Fase 6.
