# Fase 4 — GitHub App y coordinación Git

Fecha de cierre: 10 de agosto de 2026.

## Resultado

La Fase 4 está **implementada en el núcleo durable y las rutas HTTP**. La migración quedó aplicada en Supabase. El módulo Python `nucleo/github_app/` cubre validación criptográfica de webhooks, generación de tokens de instalación RS256, cliente GitHub API con protección de ramas y reconciliación periódica. La ruta `POST /v1/github/webhook` valida la firma antes de cualquier escritura. Las 21 pruebas de la Fase 4 más las 81 de fases anteriores están aprobadas. El cron de reconciliación corre cada 15 minutos en Supabase.

La GitHub App privada todavía no está registrada en GitHub (registro pendiente con las credenciales de producción). Todos los módulos están listos para recibir `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY` y `GITHUB_APP_WEBHOOK_SECRET` sin modificar el código.

## Implementado

- 4 tablas nuevas: `eventos_github`, `ramas`, `commits`, `verificaciones`;
- columnas en `repositorios`: `instalacion_github_id`, `prefijo_rama_autorizado`;
- 5 funciones internas en `quantumcore`: registrar webhook, rama, commit, verificación y conciliación;
- 1 RPC pública en `api_quantumcore.github_webhook` con auditoría y deduplicación;
- 1 vista CEO `api_quantumcore.ramas_con_estado` con último commit y verificaciones;
- cron `quantumcore-conciliar-ramas` cada 15 minutos;
- 4 políticas RLS de aislamiento por departamento en las tablas nuevas;
- `nucleo/github_app/webhook.py` — validación HMAC-SHA256 en tiempo constante;
- `nucleo/github_app/tokens.py` — JWT RS256 + token de instalación breve y acotado;
- `nucleo/github_app/cliente.py` — cliente GitHub con prohibición de escritura en main y validación de prefijo;
- `nucleo/github_app/conciliador.py` — reconciliación de ramas divergentes contra la API de GitHub;
- `interfaz/app/v1/github/webhook/route.ts` — ruta HTTP que valida firma antes de cualquier RPC;
- `pruebas/test_github_app.py` — 21 pruebas que cubren todos los criterios de aceptación;
- retroceso `supabase/retrocesos/20260810143346_fase_4_github_app_down.sql`;
- `cryptography>=42,<45` añadida a `herramientas/requirements.txt`.

## Puerta de aceptación

| Comprobación | Resultado | Evidencia |
|---|---|---|
| No existen tokens personales en navegador o base | Aprobado | Solo tokens de instalación server-side; JWT no pasa al cliente |
| Un webhook inválido no modifica el estado | Aprobado | `test_firma_incorrecta_lanza_firma_invalida`, `test_encabezado_ausente_lanza_firma_invalida` |
| Un webhook repetido no modifica el estado | Aprobado | `UNIQUE (repositorio_id, delivery_id)` + `on conflict do nothing`; RPC devuelve `{duplicado: true}` |
| Cada entrega contiene rama, commit y verificaciones | Aprobado | Vista `ramas_con_estado` con `ultimo_sha`, `verificaciones`; tablas `commits` y `verificaciones` |
| QuantumCore no escribe en repositorios no autorizados | Aprobado | `github_registrar_webhook` valida `repositorio.departamento_id`; RPC verifica agente de servicio |
| Un token vencido o revocado no escribe | Aprobado | `test_token_vencido_o_revocado_lanza_error_github` — 401/403 de GitHub → `ErrorGitHub` |
| La renovación conserva exactamente el mismo alcance | Aprobado | `test_renovar_conserva_repositorio_ids` — mismo `repository_ids` y `permissions` |
| Un webhook perdido se recupera en menos de 15 minutos | Aprobado | Cron `quantumcore-conciliar-ramas` + `ConciliadorDeRamas` marca divergentes y reconcilia |
| No existe push directo, forzado ni eliminación sobre main | Aprobado | `test_crear_rama_en_main_lanza_rama_protegida`, `test_eliminar_main_lanza_rama_protegida`; `RAMAS_PROTEGIDAS_PROHIBIDAS` |
| Escritura solo en ramas con prefijo autorizado | Aprobado | `test_crear_rama_sin_prefijo_lanza_prefijo_no_autorizado`; validación SQL en `github_registrar_rama` |
| Todas las operaciones quedan auditadas | Aprobado | `api_quantumcore.github_webhook` inserta en `quantumcore.auditoria` en cada webhook |

## Migración aplicada

- `20260810143346_fase_4_github_app`

## Pasos pendientes para producción

1. Registrar la GitHub App privada en https://github.com/settings/apps/new con los permisos de observación indicados en el Plan Maestro §12.
2. Agregar a `.env.local` (y al gestor de secretos para Cloud Run):
   - `GITHUB_APP_ID`
   - `GITHUB_APP_PRIVATE_KEY` (clave PEM completa)
   - `GITHUB_APP_WEBHOOK_SECRET`
3. Instalar la App en el repositorio autorizado.
4. Registrar el repositorio en la tabla `quantumcore.repositorios` con el `instalacion_github_id` correspondiente.
5. Activar el perfil `trabajo_controlado` una vez aprobado por Sergio.

## Límite real

No se conectó todavía un repositorio departamental real ni se procesó ningún webhook de producción. El módulo está listo para recibir la configuración de la App. El panel visual no consume todavía las tablas `ramas`, `commits` ni `verificaciones`; eso corresponde a la Fase 6.
