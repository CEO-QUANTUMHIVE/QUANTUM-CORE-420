# Fase 2 — Memoria y contexto

Fecha de cierre: 10 de agosto de 2026.

## Resultado

La Fase 2 está **completada** en el plano de datos y en el constructor local de contexto. No se declara todavía operativo el flujo completo entre agentes y departamentos: la publicación automática de sesiones y la conexión de los CEO corresponden a fases posteriores.

## Implementado

- diario estructurado de sesiones sin almacenar razonamiento privado;
- resúmenes departamentales, memorias globales y decisiones globales versionadas;
- correcciones inmutables que conservan el historial;
- procedencia hasta sesión y referencia de trabajo, commit o entrega;
- clasificación de confianza separada de la sensibilidad;
- promoción que no puede elevar confianza sin un validador autorizado;
- búsqueda textual en español con `tsvector` e índices GIN;
- búsqueda semántica con `pgvector`, dimensión 384 e índices HNSW;
- embedding local determinista para operar sin API, clave ni crédito;
- RLS forzado por identidad y departamento;
- vistas `security_invoker` y funciones de búsqueda con límites;
- constructor de contexto con departamento y repositorio obligatorios;
- separación inmutable entre control autorizado y contenido no confiable;
- contrato previo de diez casos de recuperación.

## Puerta de aceptación

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Diez casos fijos de recuperación | Aprobado 10/10 | búsqueda textual real contra Supabase |
| Aislamiento entre departamentos | Aprobado | el agente B no recuperó memoria interna del departamento A |
| Recuperación semántica aislada | Aprobado | B recuperó la memoria global promovida y no el resumen interno A |
| Trazabilidad corta | Aprobado | memoria → resumen → commit en 2 saltos |
| Corrección sin borrar historia | Aprobado | ambas versiones persistieron y solo la versión actual fue recuperada |
| Historial inmutable | Aprobado | la base rechazó modificar una versión anterior |
| Confianza sin escalada implícita | Aprobado | la base rechazó promoción global desde confianza departamental |
| Contenido sin ampliar autoridad | Aprobado | prueba de inyección indirecta y control inmutable |
| Escritura no autorizada | Aprobado | el rol autenticado no pudo insertar sesiones directamente |
| Migración reversible | Aprobado | validación transaccional previa sin cambios persistentes |
| Estado persistido | Aprobado | migración `20260810043602` registrada; 4 tablas nuevas, RLS forzado y 5 vistas nuevas |
| Pruebas locales | Aprobado | 40 pruebas y 17 subpruebas |

## Archivos principales

- `contratos/memoria/v1/casos_recuperacion.json`
- `nucleo/memoria/constructor_de_contexto.py`
- `nucleo/memoria/embedding_local.py`
- `supabase/migrations/20260810043602_fase_2_memoria_contexto.sql`
- `supabase/retrocesos/20260810043602_fase_2_memoria_contexto_down.sql`
- `herramientas/validar_fase_2_remota.py`

## Límite real

La memoria ya existe y fue verificada como infraestructura. Todavía falta que los agentes y CEO publiquen sesiones automáticamente, que el procesador de trabajos sea durable y que el panel consuma estas fuentes reales. Esos trabajos no se presentan como terminados.
