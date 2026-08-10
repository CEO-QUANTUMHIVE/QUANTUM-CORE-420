# Fase 3 — Trabajos, eventos y NodoQuantum

Fecha de cierre: 10 de agosto de 2026.

## Resultado

La Fase 3 está **completada en el núcleo durable y la conexión HTTP de NodoQuantum**. Las cinco migraciones quedaron registradas en Supabase y la ruta completa fue ejecutada con una identidad temporal real. La interfaz visual todavía no consume estos datos y no se declara conectado ningún departamento o proveedor productivo.

## Implementado

- 15 tablas nuevas para objetivos, trabajos, reservas, entregas, dependencias, eventos, aprobaciones, efectos, límites, costos, proveedores y enrutamiento;
- reclamo atómico con `FOR UPDATE SKIP LOCKED` y una sola reserva activa por trabajo;
- actividad, vencimiento a cinco minutos, recuperación y espera creciente de 1, 2, 4, 8 y 16 minutos;
- ciclo durable de Supabase Cron cada minuto, independiente de la web;
- bandejas de salida y entrada, cursores, deduplicación, cinco intentos y cuarentena;
- aprobación exacta por acción, recurso, huella, costo y vencimiento de 72 horas;
- efectos externos idempotentes y estado `reconciliando` ante resultados ambiguos;
- límites duros por trabajo y reglas para departamento, sesión o proveedor;
- catálogo de proveedores sin secretos y política de enrutamiento determinista;
- 15 RLS forzados y 15 vistas `security_invoker` nuevas;
- `ServicioOrquestador`, `ProcesadorDeFondo` y `NodoQuantum` en módulos españoles;
- perfiles fijos y versionados con denegación de rutas, herramientas, red, secretos, tiempo o costo fuera de alcance;
- cliente HTTPS saliente que no expone terminal ni interpreta texto como comando;
- seis rutas `/v1` y RPC verificadas que exigen Supabase Auth, agente de servicio, departamento, nodo saludable y capacidad activa;
- token de reserva entregado una vez y persistencia exclusiva de su huella SHA-256.

## Puerta de aceptación

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Trabajo sobrevive reinicios | Aprobado | estado y reserva leídos desde otra conexión |
| Reclamo concurrente | Aprobado | dos nodos recibieron dos trabajos distintos |
| Reserva abandonada | Aprobado | dos reservas vencidas volvieron a pendiente |
| Recuperación sin web | Aprobado | `quantumcore-procesar-fondo` activo cada minuto |
| Evento duplicado | Aprobado | un evento canónico y tres recepciones |
| Nodo revocado | Aprobado | renovación rechazada y trabajo recuperado |
| Contenido fuera de alcance | Aprobado | comando y ruta externa rechazados sin ejecutar |
| Tope duro | Aprobado | efecto detenido y trabajo fallido por `tope_excedido` |
| Aprobación exacta | Aprobado | cambio o vencimiento no autoriza el efecto |
| Resultado ambiguo | Aprobado | no reintenta hasta aportar evidencia de reconciliación |
| Aislamiento | Aprobado | RLS impidió lectura entre departamentos |
| HTTP punta a punta | Aprobado | Auth → API → reclamo → avance → entrega → Postgres |
| Retrocesos | Aprobado | las cinco migraciones poseen guion y fueron ensayadas |
| Pruebas locales | Aprobado | 63 pruebas y 17 subpruebas; lint y build correctos |

## Migraciones aplicadas

- `20260810053504_fase_3_trabajos_eventos`
- `20260810060609_fase_3_api_nodo`
- `20260810061938_fase_3_puentes_rpc_nodo`
- `20260810062607_fase_3_endurecer_alcance_nodo`
- `20260810063655_fase_3_respuestas_denegacion_nodo`

Los puentes en `public` no almacenan datos: existen porque el proyecto remoto expone ese esquema mediante PostgREST. Sólo `service_role` puede ejecutarlos; `anon` y `authenticated` están revocados. El control real permanece en `api_quantumcore` y `quantumcore`.

## Límite real

No se conectó todavía un CEO departamental real, una VM permanente, la GitHub App ni un proveedor externo. La prueba utilizó una identidad temporal y eliminó sus datos al finalizar. El panel sigue mostrando demostración hasta que consuma estas fuentes en la siguiente integración visual. No se ejecutó ningún despliegue, compra, migración destructiva ni comunicación externa.
