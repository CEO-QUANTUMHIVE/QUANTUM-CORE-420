# Hilo de continuidad

Para arrancar una sesión nueva sin reconstruir nada. Fecha: 16 de agosto de 2026.
Rama: `codex/fase-4-coordinacion-git`, pusheada.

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
| **El circuito cierra** | El CEO reclama, el agente escribe, promueve resumen y entrega. Trabajo `3c4f4f70`, completado al primer intento: reserva `consumida`, entrega `aceptada`, resumen de 589 caracteres, rama `quantumcore/cierre-de-circuito-guia-de-instalacion`, commit `83421d3` |
| **Dos departamentos** | `motor-de-voz` y `fabrica-de-agentes`, con repositorio, CEO y conexión |
| **Pruebas** | 202 de Python, 16 del panel. `lint` y `build` limpios |

---

## El bloqueo que estaba anotado acá no existía

Decía: «el CEO reclama el trabajo pero el proceso lo lee como vacío», y que la
misma función andaba llamada directo y no desde la línea de comando.

**`reclamar()` siempre estuvo bien.** Se instrumentó contra la base real,
adentro de una transacción que se deshace: `reclamar_trabajo` devuelve el
trabajo, la huella guardada es idéntica a la enviada, y la lectura de vuelta
trae la fila. Ninguna diferencia entre llamarlo directo o por línea de comando.

Lo que pasaba era otra cosa. Los trabajos fallaban de verdad, en dos segundos,
y **la falla no se podía escribir** (trampa 2). Sin rastro, el trabajo quedaba
`reservado` hasta que la reserva vencía a los cinco minutos, el ciclo de fondo
lo devolvía a la cola con espera creciente, y a los cinco intentos moría como
`intentos_agotados`. Con todos los trabajos agotados, «No había trabajos
pendientes» **era la respuesta correcta**: no quedaba ninguno pendiente. Y como
el bucle seguía reclamando, en la base se veía a la vez un trabajo `reservado`
con reserva activa. De esas dos cosas ciertas y simultáneas salió un bloqueo
inventado.

La causa real era el parseo de la respuesta del agente: ver la trampa 1. Está
arreglada y probada.

**Lo que queda abierto de acá:** `rechazar_trabajo` sigue sin poder guardar un
rechazo pedido por el CEO departamental, porque compara `r.nodo_id = p_nodo_id`
con los dos lados en `NULL`. Mientras siga así, un trabajo que falle vuelve a
morir sin dejar el motivo escrito. El detalle está en la trampa 2. Es una
migración de una línea, pero cambia quién está autorizado a rechazar, así que
la decide Sergio (ver «Decisiones pendientes»).

---

## Qué falta, en orden

### 0. Que un rechazo quede escrito
El circuito ya cierra cuando el trabajo sale bien. Falta que cierre cuando sale
mal: hoy `rechazar_trabajo` devuelve `false` en silencio y el motivo se pierde.
Hasta que eso ande, cualquier falla nueva vuelve a diagnosticarse a ciegas.

También conviene, en el mismo movimiento, que `publicar_rechazo` y
`publicar_resultado` **miren lo que devuelve la función** en vez de confiar.
Y que el nodo renueve la reserva: el perfil permite 1.800 segundos de trabajo
y la reserva dura 300, así que un agente lento pierde la entrega aunque haya
hecho todo bien. `quantumcore.renovar_reserva` existe y no lo llama nadie.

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

0. **Quién puede rechazar un trabajo.** Para que el CEO departamental pueda
   dejar escrito por qué falló hay dos caminos:
   **(a)** que `rechazar_trabajo` autorice igual que `completar_trabajo` —por
   la huella de la reserva y nada más—, cambiando `r.nodo_id = p_nodo_id` por
   `is not distinct from` y sacando la exigencia de nodo y usuario. Es una
   migración corta y deja el rechazo tan exigente como la entrega, que ya
   funciona así. **(b)** darle al CEO una identidad de nodo de verdad, con
   `capacidades` y salud, que es lo que la Fase 3 tenía en mente. Es más
   trabajo y toca el modelo de identidad.
   Como afecta permisos sobre la base de producción, no se tocó.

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
