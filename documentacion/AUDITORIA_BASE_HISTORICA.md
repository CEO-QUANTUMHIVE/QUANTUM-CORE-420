# Retiro de la base histórica de QuantumCore

Fecha de verificación y retiro: 10 de agosto de 2026.

Proyecto Supabase: `okknbcumosciujogcqtc`.

## Resultado final

La implementación anterior de QuantumCore ocupaba 24 tablas en el esquema `public`. El núcleo nuevo no tenía claves foráneas, vistas ni funciones que dependieran de ellas.

Sergio ordenó explícitamente eliminar únicamente esas tablas, sin respaldo. La migración `20260810035311_eliminar_tablas_legacy_quantumcore_anterior` fue probada primero dentro de una transacción revertida y luego aplicada y registrada de forma definitiva.

## Alcance eliminado

Se eliminaron exclusivamente:

`agent_bindings`, `agents`, `approvals`, `artifacts`, `audit_logs`, `context_packs`, `conversations`, `decisions`, `events`, `executions`, `ideas`, `jobs`, `mcp_servers`, `memories`, `messages`, `organizations`, `projects`, `provider_configs`, `repo_connections`, `skills`, `tasks`, `tools`, `users` y `worker_definitions`.

La migración no usa `CASCADE`. De ese modo, cualquier dependencia externa no detectada habría bloqueado la operación en lugar de borrar objetos ajenos.

También se eliminaron definitivamente las siete filas que contenía el legado: cuatro agentes, una idea y dos memorias. Como la orden fue ejecutarla sin respaldo, esos datos no pueden reconstruirse desde esta migración.

## Verificación posterior

- 0 de las 24 tablas legacy permanecen en `public`;
- la migración de retiro figura en `supabase_migrations.schema_migrations`;
- permanecen 10 tablas en `quantumcore`;
- las 10 tablas conservan RLS habilitado y forzado;
- permanecen 8 vistas `security_invoker` en `api_quantumcore`;
- no se modificó `auth.users` ni ningún esquema administrado por Supabase;
- no se eliminó ninguna tabla ajena a la lista aprobada.

## Decisión arquitectónica

La aplicación anterior no es una dependencia operativa ni una fuente de datos para el QuantumCore nuevo. Su código puede consultarse por separado únicamente como inspiración o evidencia de diseño. No se migrarán ni recrearán automáticamente sus tablas o datos.

La Fase 2 continúa exclusivamente sobre `quantumcore` y `api_quantumcore`.
