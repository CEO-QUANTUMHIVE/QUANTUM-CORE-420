# Fase 1 — Estado verificable del cimiento

Fecha de corte: 10 de agosto de 2026.

## Resultado actual

La Fase 1 está **en curso**. Este incremento crea el plano de datos inicial, el contrato de transporte futuro y el grafo semántico local. No activa todavía el procesador de eventos, la memoria semántica, los trabajos ni conexiones reales con departamentos.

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
| Instalación limpia y pruebas Python | Verificado localmente | 17 pruebas aprobadas con `python -m unittest discover -s pruebas -p "test_*.py" -v` |
| Interfaz existente compila y pasa sus pruebas | Verificado localmente | compilación y 2 pruebas aprobadas con `npm.cmd test` dentro de `interfaz/` |
| Migración sube y retrocede en una base desechable | Pendiente de infraestructura local | Requiere Docker o una base Supabase de pruebas; Docker no está instalado en esta máquina |
| Un departamento no lee otro | Diseñado y cubierto por pgTAP | `supabase/tests/fase_1_aislamiento_test.sql` |
| Repositorio sin secretos versionados | Verificado en este incremento | revisión de patrones sensibles; solo quedan referencias `env(...)` de la plantilla local de Supabase |
| Contrato futuro de transporte ejecutable | Cubierto localmente | `pruebas/test_contratos_transporte.py` |
| Trazabilidad fase-tabla-evento | Cubierto localmente | `contratos/datos/mapa_tablas_por_fase.json` |

La puerta completa de la Fase 1 permanecerá abierta hasta ejecutar realmente la migración y pgTAP contra Postgres/Supabase. No se avanzará a la Fase 2 como si esa prueba ya hubiese ocurrido.

## Qué sigue dentro de la Fase 1

1. Levantar una base desechable cuando exista Docker o un proyecto Supabase de pruebas autorizado.
2. Ejecutar migración, semillas, pgTAP y retroceso.
3. Corregir cualquier diferencia real encontrada por Postgres.
4. Cerrar la puerta de aceptación y recién entonces abrir la Fase 2.
