# Fase 1 — Estado verificable del cimiento

Fecha de corte: 10 de agosto de 2026.

## Resultado actual

La Fase 1 está **completada**. Este incremento crea y verifica el plano de datos inicial, el contrato de transporte futuro y el grafo semántico local. No activa todavía el procesador de eventos, la memoria semántica, los trabajos ni conexiones reales con departamentos; esas capacidades pertenecen a fases posteriores.

## Implementado en este incremento

- configuración local reproducible de Supabase;
- esquemas `quantumcore` privado y `api_quantumcore` expuesto;
- las diez tablas centrales previstas para la Fase 1;
- identidad federada por `auth.users`, agentes, CEO y departamentos;
- RLS forzado, funciones de autorización y vistas de solo lectura;
- referencias opacas a credenciales, sin secretos almacenados;
- auditoría inmutable en la base;
- migración ascendente y guion explícito de retroceso;
- contrato JSON versionado del sobre de eventos;
- catálogo cerrado de los ocho tipos de evento iniciales;
- mapa vinculante de tablas por fase y trazabilidad evento-tabla;
- pruebas Python del contrato, el mapa y el grafo;
- pruebas pgTAP de aislamiento entre departamentos;
- grafo semántico determinista generado con Python local, sin API y sin créditos;
- ganchos versionados para actualizar el grafo antes de cada confirmación y al cambiar de rama.

## Puerta de aceptación

| Comprobación | Estado | Evidencia |
|---|---|---|
| Instalación limpia y pruebas Python | Verificado localmente | 20 pruebas aprobadas con `python -m unittest discover -s pruebas -p "test_*.py" -v` |
| Interfaz existente compila y pasa sus pruebas | Verificado localmente | compilación y 2 pruebas aprobadas con `npm.cmd test` dentro de `interfaz/` |
| Migración sube y retrocede en Postgres | Verificado remotamente | subida transaccional, aplicación definitiva y ensayo de retroceso aprobados en Postgres 17.6 |
| Un departamento no lee otro | Verificado remotamente | 19 pruebas pgTAP aprobadas y revertidas sin dejar datos de prueba |
| Repositorio sin secretos versionados | Verificado en este incremento | revisión de patrones sensibles; solo quedan referencias `env(...)` de la plantilla local de Supabase |
| Contrato futuro de transporte ejecutable | Cubierto localmente | `pruebas/test_contratos_transporte.py` |
| Trazabilidad fase-tabla-evento | Cubierto localmente | `contratos/datos/mapa_tablas_por_fase.json` |

La puerta de aceptación de la Fase 1 quedó cerrada el 10 de agosto de 2026. La migración `20260810004202` figura registrada en `supabase_migrations.schema_migrations`; existen 10 tablas con RLS habilitado y forzado y 8 vistas de invocador. Posteriormente, la migración autorizada `20260810035311` retiró las 24 tablas del QuantumCore anterior sin alterar el núcleo nuevo.

## Continuidad

La Fase 2 fue completada el 10 de agosto de 2026 únicamente sobre los esquemas nuevos `quantumcore` y `api_quantumcore`. El código histórico continúa separado y se consulta solo como inspiración. Toda capacidad nueva mantiene el aislamiento por departamento y no recrea las tablas retiradas.
