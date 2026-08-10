# Auditoría de la base histórica de QuantumCore

Fecha de verificación: 10 de agosto de 2026.

Proyecto Supabase: `okknbcumosciujogcqtc`.

## Resultado

La base histórica es accesible y corresponde a la implementación anterior de QuantumCore. Se auditó mediante consultas `SELECT` directas a Postgres y mediante el catálogo REST. No se copiaron secretos al repositorio.

El cimiento nuevo de la Fase 1 fue instalado en esquemas separados. No se borró, renombró ni movió ninguna tabla histórica.

## Inventario histórico

- Postgres 17.6;
- 24 tablas en `public`;
- 24 claves primarias, 31 claves foráneas y 1 restricción única;
- 4 migraciones históricas registradas;
- extensión `vector` 0.8.2 disponible;
- 4 agentes, 1 idea y 2 memorias;
- las otras 21 tablas no contienen filas;
- 0 usuarios en `auth.users`.

Tablas históricas:

`agent_bindings`, `agents`, `approvals`, `artifacts`, `audit_logs`, `context_packs`, `conversations`, `decisions`, `events`, `executions`, `ideas`, `jobs`, `mcp_servers`, `memories`, `messages`, `organizations`, `projects`, `provider_configs`, `repo_connections`, `skills`, `tasks`, `tools`, `users` y `worker_definitions`.

## Qué se conserva como fuente útil

- `agents`: modelo anterior de agentes y datos operativos de Dominus;
- `memories`: dos memorias históricas que deben migrarse con procedencia en la fase correspondiente;
- `ideas`: una idea histórica que debe conservarse;
- `events`, `jobs`, `executions` y `approvals`: referencias de diseño para las fases de transporte y trabajos;
- `provider_configs`, `mcp_servers`, `repo_connections` y `worker_definitions`: referencias para adaptadores y conexiones futuras;
- `vector`: extensión disponible para la memoria semántica futura.

Las tablas históricas no se incorporan automáticamente al esquema nuevo. Se consultan como legado hasta que exista una transformación explícita y reversible.

## Límite de seguridad detectado

Las 24 tablas históricas tienen RLS habilitado, pero cada una conserva una política `Permitir todo temporalmente` con condición `true` para el rol `public`. Además, `anon` y `authenticated` tienen privilegios amplios sobre esas tablas.

Eso significa que el legado no debe considerarse un plano de control seguro. El esquema nuevo no hereda esas políticas: sus diez tablas usan RLS forzado y autorización por departamento.

No se cerraron las políticas históricas durante esta auditoría porque podría interrumpirse la aplicación anterior. La decisión correcta requiere confirmar una de estas dos opciones:

1. mantener temporalmente la aplicación histórica y aislarla mediante un adaptador controlado;
2. retirar la aplicación histórica y revocar el acceso público a sus 24 tablas.

## Verificación del cimiento nuevo

- migración `20260810004202_fase_1_cimiento_plano_control` aplicada y registrada;
- 10 tablas en `quantumcore`;
- RLS habilitado y forzado en las 10 tablas;
- 8 vistas `security_invoker` en `api_quantumcore`;
- 19 pruebas pgTAP aprobadas;
- guion de retroceso probado dentro de una transacción y revertido;
- 7 filas históricas preservadas después de todas las pruebas.

## Conclusión

La Fase 1 nueva puede cerrarse. La base histórica sirve como fuente de conocimiento y piezas funcionales, pero no debe mezclarse directamente con el plano nuevo ni exponerse como si sus políticas temporales fueran autorización real.
