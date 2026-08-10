# QuantumCore

QuantumCore es el centro operativo interno de QuantumHive: el orquestador general, la memoria global, el puente entre departamentos y el enrutador de proveedores, modelos, nubes y nodos de ejecución.

Su CEO general es **Dominus**. Cada departamento conserva un CEO propio, subagentes, repositorio, base de datos, memoria colectiva y grafo Graphify aislados. QuantumCore coordina el conjunto sin absorber la verdad interna de cada módulo.

## Mapa conceptual

```mermaid
flowchart TB
    Sergio["Sergio - autoridad final"] --> Dominus["Dominus - CEO general"]
    Dominus --> Core["QuantumCore - panel y plano de control"]

    Core --> Memoria["Memoria global"]
    Core --> Orquestacion["Objetivos, trabajos y aprobaciones"]
    Core --> Bus["Bus de eventos durable"]
    Core --> Recursos["Proveedores, modelos, nubes y nodos"]
    Core --> Metagrafo["Registro relacional, metagrafo y métricas"]
    Core --> Guardia["Cron + Scheduler + reconciliación"]

    Bus <--> CEOWeb["CEO Fábrica Web"]
    Bus <--> CEOVoz["CEO Motor de Voz"]
    Bus <--> CEOVideo["CEO Catálogo de Videos"]
    Guardia --> Bus

    CEOWeb --> Web["Repositorio + base + memoria + grafo"]
    CEOWeb --> AgentesWeb["OpenCode / Codex / subagentes"]
    CEOVoz --> Voz["Repositorio + base + memoria + grafo"]
    CEOVoz --> AgentesVoz["Claude Code / subagentes"]
    CEOVideo --> Video["Repositorio + base + memoria + grafo"]
    CEOVideo --> AgentesVideo["Agentes especializados"]

    Core -. "consulta y acción tipada" .-> CEOWeb
    Core -. "consulta y acción tipada" .-> CEOVoz
    Core -. "consulta y acción tipada" .-> CEOVideo
```

## Responsabilidades del núcleo

1. Mantener la memoria operativa global con procedencia y contexto por departamento.
2. Convertir objetivos en trabajos durables, trazables, aprobables y recuperables.
3. Coordinar a Dominus con los CEO departamentales sin dirigir cada subagente desde el centro.
4. Registrar departamentos, repositorios, agentes, capacidades, dependencias y métricas.
5. Elegir proveedores, modelos, nubes y nodos según políticas explícitas.
6. Consultar y accionar módulos externos mediante eventos y contratos tipados.

## Arquitectura federada

- Los **eventos** comunican qué pasó mediante bandejas transaccionales, transporte HTTPS y deduplicación.
- Los **adaptadores, API y MCP** permiten consultar o actuar.
- La **memoria** conserva decisiones, estado y conocimiento útil.
- Cada **grafo Graphify** explica las relaciones internas de un solo repositorio.
- El **metagrafo** es una proyección del registro central: registra relaciones globales y referencias, no copia todos los grafos.
- **Supabase/Postgres** mantiene el plano de control durable de QuantumCore.
- Cada departamento conserva su base y su verdad de dominio.

No existe una base gigante ni un grafo gigante. Catálogo de Videos, Fábrica Web, Motor de Voz y los futuros departamentos viven en repositorios independientes.

## Estado real

Opus emitió `APROBADO CON CAMBIOS` y, después de incorporar las correcciones, reevaluó los seis P0 como cerrados en el documento. Sergio aprobó la versión 2 el 9 de agosto de 2026 y autorizó el comienzo ordenado de la Fase 1.

La **Fase 1 está completada**. El cimiento fue aplicado al proyecto Supabase remoto de QuantumCore: esquema central versionado, aislamiento RLS, contrato de eventos, mapa vinculante de tablas y grafo semántico sin API. La migración ascendente, las 19 pruebas pgTAP y el guion de retroceso fueron ejecutados contra Postgres 17.6.

La **Fase 2 está completada en su capa de datos y contexto**. Supabase contiene sesiones, resúmenes departamentales, memorias globales y decisiones globales versionadas; recuperación textual y semántica con aislamiento; procedencia verificable; correcciones inmutables; confianza y sensibilidad separadas. El constructor local entrega permisos y herramientas como control inmutable y todo recuerdo como contenido no confiable. La migración `20260810043602_fase_2_memoria_contexto` quedó registrada y los diez casos fijos de recuperación pasaron contra la base remota.

La **Fase 3 está completada en su núcleo durable y su API de NodoQuantum**. Supabase contiene objetivos, trabajos, reservas, entregas, dependencias, bandejas de eventos, aprobaciones, efectos externos, límites, costos, proveedores y enrutamiento. `pg_cron` ejecuta el ciclo de recuperación cada minuto sin depender de tráfico web. Las rutas HTTPS autentican al nodo con Supabase Auth, conservan sólo la huella del token de reserva y vuelven a validar usuario, departamento, nodo y capacidad en cada operación. La prueba real de punta a punta completó Auth → API → reclamo → avance → entrega → Postgres.

La base histórica fue retirada por orden explícita de Sergio. La migración `20260810035311_eliminar_tablas_legacy_quantumcore_anterior` eliminó únicamente sus 24 tablas públicas y sus 7 registros, sin respaldo y sin `CASCADE`. El núcleo nuevo quedó intacto y, después de la Fase 3, posee 29 tablas con RLS habilitado y forzado y 28 vistas `security_invoker`.

La carpeta `interfaz/` contiene una demostración visual nueva y seis rutas reales de servidor para `NodoQuantum`. La pantalla todavía muestra datos demostrativos y aún no consume memoria, trabajos ni proveedores; las rutas `/v1/trabajos/*` y `/v1/eventos/entrada` sí están conectadas al núcleo durable y pasaron una prueba HTTP real. La GitHub App, los CEO departamentales y los proveedores reales siguen desconectados hasta sus fases correspondientes.

El código de la aplicación histórica permanece separado y puede consultarse como inspiración. No es una dependencia operativa, no aporta datos al núcleo nuevo y no se fusionará con esta rama limpia.

## Abrir la demostración visual

```powershell
cd interfaz
npm.cmd install
npm.cmd run dev
```

Luego abrir `http://localhost:3000`.

## Documentación

- [`documentacion/PLAN_MAESTRO_IMPLEMENTACION.md`](documentacion/PLAN_MAESTRO_IMPLEMENTACION.md): documento rector completo, fases, seguridad y criterios de aceptación.
- [`documentacion/INSTRUCCION_AUDITORIA_OPUS.md`](documentacion/INSTRUCCION_AUDITORIA_OPUS.md): instrucción lista para la verificación final de Opus.
- [`documentacion/AUDITORIA_OPUS.md`](documentacion/AUDITORIA_OPUS.md): informe completo de Opus con 6 P0, 8 P1, 9 P2, pruebas y anexo de correcciones.
- [`documentacion/PLAN_SIMPLE_QUANTUMCORE.md`](documentacion/PLAN_SIMPLE_QUANTUMCORE.md): resumen conceptual previo.
- [`documentacion/ARQUITECTURA.md`](documentacion/ARQUITECTURA.md): fronteras entre QuantumCore y los departamentos federados.
- [`documentacion/GLOSARIO.md`](documentacion/GLOSARIO.md): terminología obligatoria en español.
- [`interfaz/README.md`](interfaz/README.md): uso y límites de la demostración visual.
- [`documentacion/FASE_1_ESTADO.md`](documentacion/FASE_1_ESTADO.md): avance real, evidencia y puerta de aceptación de la Fase 1.
- [`documentacion/FASE_2_ESTADO.md`](documentacion/FASE_2_ESTADO.md): memoria, contexto, evidencia remota y puerta de aceptación de la Fase 2.
- [`documentacion/FASE_3_ESTADO.md`](documentacion/FASE_3_ESTADO.md): trabajos, eventos, NodoQuantum, controles duros y evidencia de punta a punta.
- [`documentacion/AUDITORIA_BASE_HISTORICA.md`](documentacion/AUDITORIA_BASE_HISTORICA.md): alcance eliminado, autorización y verificación posterior del retiro del legado.
- [`contratos/`](contratos/): contratos versionados de datos y transporte.
- [`supabase/`](supabase/): configuración, migraciones, retrocesos y pruebas de aislamiento.
- [`herramientas/`](herramientas/): validaciones locales y remotas, prueba HTTP, concurrencia y actualización reproducible del grafo.
- [`graphify-out/`](graphify-out/): grafo aislado y reconstruible de este repositorio.

El grafo Graphify se reconstruye desde este repositorio y sus etiquetas propias están en español. Sus capas estructural y semántica se actualizan localmente antes de confirmar cambios y al cambiar de rama. La capa semántica usa un script Python determinista: **no usa APIs, claves ni créditos**.

Para activar los ganchos versionados en una copia nueva:

```powershell
powershell -ExecutionPolicy Bypass -File herramientas/instalar_ganchos_grafo.ps1
```

## Regla de implementación

No se empieza una fase si la anterior no pasa su puerta de aceptación. Ninguna pantalla, conexión o agente puede mostrarse como operativo sin datos reales y una prueba verificable de punta a punta. El contenido recuperado es dato no confiable: sólo los controles estructurados, autenticados y autorizados pueden producir acciones.
