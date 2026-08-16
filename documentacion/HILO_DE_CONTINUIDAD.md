# Hilo de continuidad

Para arrancar una sesión nueva sin reconstruir nada. Fecha: 16 de agosto de 2026.
Rama: `codex/fase-4-coordinacion-git`, commit `1bf5efd`, pusheada.

---

## Lo primero que tenés que leer

1. `AGENTS.md` — **regla dura: primero Graphify, después los archivos.**
2. `documentacion/ERRORES_Y_TRAMPAS.md` — trece errores ya cometidos acá y la
   regla que salió de cada uno. Leerlo entero ahorra horas.
3. `documentacion/planes/PLAN_OPERATIVO.md` — qué falta y en qué orden.

---

## Qué funciona, probado contra los servicios reales

| Pieza | Evidencia |
|---|---|
| **Panel publicado** | `https://quantumcore-panel-3eb2wgn6xa-uc.a.run.app`, clave `probando123`. Cloud Run, proyecto `bubbly-stone-502214-u7`, región `us-central1` |
| **Candado del panel** | Sin cookie: 401. Clave equivocada: 401. Correcta: entra. Cookie de un año |
| **Dominus conversa** | Groq, `openai/gpt-oss-120b`, contra el Supabase real |
| **Delegar desde el chat** | Propone en una tarjeta, Sergio aprueba con un clic. Idempotente: el mismo botón dos veces devuelve el mismo trabajo. Departamento inventado: rechazado |
| **Dominus lee memoria** | Cita resúmenes reales y contesta «no tengo esa información» cuando no está en su contexto |
| **Memoria del departamento** | `validar_memoria_remota.py` recorre delegar → reclamar → promover → entregar → leer, y confirma desde otra conexión |
| **Proveedores desde Python** | Groq responde. Antes daba 403 por la firma de `urllib` |
| **Las fallas quedan escritas** | El nodo publica el rechazo con el motivo |
| **Dos departamentos** | `motor-de-voz` y `fabrica-de-agentes`, con repositorio, CEO y conexión |
| **Pruebas** | 202 de Python, 16 del panel. `lint` y `build` limpios |

---

## El bloqueo abierto, y es uno solo

**El CEO reclama el trabajo pero el proceso lo lee como vacío.**

Corriendo `ceo_departamental.py`, el trabajo queda `reservado` en la base con
reserva activa —o sea: el reclamo funcionó— pero el proceso imprime «No había
trabajos pendientes» y no ejecuta nada.

Ya se descartó una causa: `reclamar` usaba
`select row_to_json(t) from quantumcore.reclamar_trabajo(...) t`, que devuelve
una fila de nulos aunque la reserva se cree. Se reescribió para preguntar «qué
reservé yo» por la huella del token, y **así funciona cuando se lo llama
directo**:

```
reclamar -> id=abcaec76 | titulo=Redactar el README de la Fabrica
```

Desde la línea de comando sigue sin funcionar. Misma función, mismo código.
Esa diferencia es lo que falta entender.

**Por dónde seguir:** instrumentar `ClienteDeControlPostgres.reclamar` con la
huella y el resultado de las dos consultas, correr el CEO, y comparar con la
llamada directa. La respuesta está en esa diferencia.

Cuando eso ande, el circuito cierra: el agente escribe el README, promueve el
resumen y entrega. Con eso la Fase 5a deja de estar aprobada con dobles.

---

## Qué falta, en orden

### 0. Cerrar el circuito
El bloqueo de arriba. Nada más importa hasta que un trabajo se ejecute.

### 1. Sesiones que no se borran
La tabla `sesiones` existe y está vacía; el chat guarda los turnos sólo en el
navegador, así que recargar borra la conversación. Sergio lo reclamó dos veces.
Es corto.

### 2. El selector de proyecto del panel
«Proyecto activo» sigue siendo una lista fija de cuatro nombres inventados en
`page.tsx`. El chat ya tiene su propio selector de departamento, que sí
funciona; falta que el de arriba sea real o se saque.

### 3. El router de agentes e inteligencias
`politicas_enrutamiento`, `proveedores` y `capacidades` están modeladas y
vacías. Son **dos** routers: qué cerebro razona y qué manos ejecutan.
La decisión de diseño ya tomada: **la política decide, el modelo propone.**
Falta un adaptador para Antigravity.

### 4. Memoria global y control de gasto
`memorias_globales`, `costos` y `limites_gasto`, todas vacías.

### 5. Las áreas de demostración del panel
Centro, Proyectos, Trabajos y Memoria muestran datos fijos. Trabajos conviene
conectarla temprano.

### 6. Publicar las ramas del agente
`AdaptadorModeloDirecto` confirma local pero no hace push. Falta usar el token
de instalación de la GitHub App.

### 7. Mover el panel fuera de GCP
Los créditos de Google se agotan. El `Dockerfile` no depende de nada de Google:
corre igual en la VM de Oracle, Fly o Render. La VM de Oracle está a medio
crear —la red existe, falta la instancia—.

---

## Decisiones pendientes de Sergio

1. **El system prompt de Dominus lo inventó el asistente.** Vive en
   `interfaz/app/v1/dominus/conversar/route.ts`. Sergio tiene uno escrito.
2. **La clave del panel es `probando123`**, elegida en el apuro. Es una
   variable de entorno del servicio: cambiarla lleva treinta segundos e
   invalida todas las sesiones.
3. **Las credenciales están como variables de entorno en Cloud Run**, visibles
   para cualquiera con acceso al proyecto. Cuando entre alguien más, van a
   Secret Manager.
4. **La GitHub App sigue en `repository_selection: all`** sobre los 13 repos.
   Mientras siga así, la puerta de la Fase 4 no es demostrable.
5. **Se relajó la política `iam.allowedPolicyMemberDomains`** a nivel proyecto
   para poder publicar el panel. Es reversible.

---

## Comandos

```bash
python herramientas/iniciar_panel.py                         # panel local
python herramientas/ceo_departamental.py fabrica-de-agentes "C:\Users\sergio\Desktop\FABRICA-DE-AGENTES" --un-ciclo
python herramientas/validar_memoria_remota.py fabrica-de-agentes
python -m pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py -q
cd interfaz && npm test
gcloud run deploy quantumcore-panel --source interfaz --region us-central1 --project bubbly-stone-502214-u7
graphify query "lo que busques"                              # ANTES de abrir archivos
```

El CEO usa `--agente modelo` por defecto, que trabaja con las claves de API.
Con `--agente claude-code` usa la CLI, que **falla con `Not logged in`** cuando
la invoca otro proceso.
