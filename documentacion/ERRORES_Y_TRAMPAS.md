# Errores cometidos y trampas del terreno

Lista honesta de cosas que salieron mal, para que el próximo agente no las
repita. No es una lista de curiosidades: cada una costó horas o dinero.

Está ordenada por lo que más caro sale.

---

## 1. Tragarse las fallas del agente

**Qué pasé.** `NodoQuantum` no capturaba las excepciones del ejecutor. Cuando
el agente fallaba, la excepción subía, el trabajo quedaba reservado y la
reserva vencía sola. En la base no quedaba **nada**: ni motivo, ni evento, ni
rastro. Un trabajo agotó sus cinco intentos sin que se pudiera saber por qué.

**Lo que hice mal encima.** Le pedí tres veces a Sergio que me pegara la
salida de su terminal, en vez de hacer que el sistema registrara su propia
falla. Eso es tirarle el trabajo de diagnóstico al usuario.

**Regla.** Si algo puede fallar en una máquina que no es la tuya, tiene que
dejar el motivo escrito donde se pueda leer después. `nodo.py` ahora publica
el rechazo con el motivo, y `ceo_departamental.py` lo guarda con
`quantumcore.rechazar_trabajo`.

---

## 2. Una verificación que se borraba a sí misma

**Qué pasé.** `validar_memoria_remota.py` terminaba comprobando que una
reserva ya consumida no deja escribir. Esa prueba provoca un error a
propósito, y yo la resolvía con `conexion.rollback()`. El rollback deshacía
**la transacción entera**: la delegación, el resumen promovido y la entrega.

El verificador imprimía «Todo en orden» sobre una tabla vacía. Lo descubrí de
casualidad, mirando la tabla.

**Regla.** Una prueba que provoca un error va sobre un `savepoint`, nunca
sobre la transacción. Y toda verificación termina comprobando desde **otra
conexión** que lo escrito quedó confirmado. Si no, sólo estás verificando lo
que se ve desde adentro de algo que después se borra.

---

## 3. Leer una variable de entorno donde no existe todavía

**Qué pasé.** Puse la guardia del panel en `app/layout.tsx`, un componente de
servidor. Dentro del contenedor, `process.env.PANEL_TOKEN` queda resuelto al
**construir la imagen** —cuando no hay credenciales, porque las credenciales
entran al desplegar—. Resultado: el layout daba el panel por abierto y **la
pantalla de ingreso nunca aparecía**, mientras las rutas `/v1` sí exigían la
clave y devolvían 401.

Sergio vio un panel roto donde nada cargaba y no había forma de entrar.

**Lo que probé y no sirvió.** Leerla por corchetes —`process.env["PANEL_TOKEN"]`—
para que el empaquetador no la reemplace. Gastó un ciclo de despliegue entero.

**Regla.** En este stack, las variables de entorno **sólo son confiables
dentro de una ruta `/v1`**, que se ejecuta al llegar la petición. Si el
navegador necesita saber algo que depende del entorno, que se lo pregunte a
una ruta. `PuertaDelPanel` hace exactamente eso.

---

## 4. Traer una biblioteca de tipos entera para arreglar dos errores

**Qué pasé.** `next build` no compilaba por `worker/index.ts` y `db/index.ts`,
que usan tipos de Cloudflare. Instalé `@cloudflare/workers-types` y lo puse en
`tsconfig.json`. Eso **reemplaza los tipos del navegador**: de golpe
`r.json()` devolvía `unknown` y rompió los componentes del panel.

**Regla.** Antes de traer un paquete de tipos, mirá qué reemplaza.
`tipos-cloudflare.d.ts` declara lo mínimo en veinte líneas y no pisa nada.
Ojo: un archivo `.d.ts` con `import` o `export` deja de ser global y sus
declaraciones no aplican.

---

## 5. Bajarle el contador de intentos a un trabajo

**Qué pasé.** Para reintentar un trabajo trabado le puse `intento_actual = 0`.
`reclamar_trabajo` emite un evento con clave de idempotencia
`trabajo-reservado:<trabajo_id>:<intento>`. Al volver a intento 1, la clave ya
existía → `UniqueViolation`.

Peor: ese trabajo era el primero de la cola, así que **la excepción bloqueaba
al departamento entero**. Ningún trabajo se podía reclamar más.

**Regla.** El contador de intentos **nunca baja**. Si querés reintentar,
delegá un trabajo nuevo. Si un trabajo quedó envenenado, cancelalo:

```sql
update quantumcore.trabajos
set estado = 'cancelado', motivo_detencion = '...', terminado_en = now()
where id = '...';
```

---

## 6. Devolver un trabajo a `pendiente` sin liberar su reserva

**Qué pasé.** `update trabajos set estado='pendiente'` a mano, dejando la
reserva en `activa`. El siguiente reclamo choca contra
`reservas_trabajo_activa_idx`, que es único por trabajo mientras la reserva
esté `activa` o `suspendida`.

**Regla.** Quien libera el trabajo libera la reserva, y en ese orden. La
tabla tiene un `check` que exige `liberada_en` y `motivo_liberacion` cuando el
estado deja de ser activo:

```sql
update quantumcore.reservas
set estado='liberada', liberada_en=now(), motivo_liberacion='...'
where trabajo_id='...' and estado='activa';
```

Lo correcto casi siempre es no tocar nada y dejar que
`quantumcore.procesar_ciclo_fondo()` haga el barrido: vence las reservas y
devuelve los trabajos a la cola con espera creciente.

---

## 7. Creerle a `row_to_json` sobre una función que devuelve un tipo compuesto

**Qué pasé.** El nodo reclamaba así:

```sql
select row_to_json(t) from quantumcore.reclamar_trabajo(...) t
```

`reclamar_trabajo` devuelve `quantumcore.trabajos`. En esa forma, **llegaba
una fila de nulos aunque la reserva se hubiera creado de verdad**: el trabajo
quedaba tomado en la base y el nodo creía que no había nada que hacer. Se
agotaban los reintentos sin que nadie ejecutara nunca.

Es la peor clase de error: silencioso, con efecto colateral real.

**Regla.** No preguntes «¿qué me devolvió la función?». Preguntá **«qué quedó
escrito»**, identificándote con algo que sólo vos tenés:

```sql
select row_to_json(t) from quantumcore.trabajos t
join quantumcore.reservas r on r.trabajo_id = t.id
where r.huella_token = %s and r.estado = 'activa'
```

---

## 8. Un `$` adentro de `.env.local`

**Qué pasé.** La clave del panel era `$Ergio1993`. Vite expande `$Ergio1993`
como el nombre de otra variable, que no existe, así que **el secreto llegaba
vacío**. El candado parecía no funcionar cuando en realidad no había clave.

**Regla.** Todo valor con `$` va entre comillas simples.
`iniciar_panel.py` ya lo hace al generar el archivo, pero si editás a mano,
acordate.

---

## 9. `Python-urllib` está en la lista negra de Cloudflare

**Qué pasé.** El adaptador de proveedores en Python recibía `403` de Groq con
`browser_signature_banned`. Perdí un rato buscando el problema en la clave.
**La clave estaba bien: rechazaban al cliente por su firma HTTP.**

**Regla.** Todo cliente HTTP propio se anuncia con `User-Agent`. El del panel
en TypeScript nunca tuvo el problema porque `fetch` manda uno.

---

## 10. Pedirle salida estructurada a un modelo que razona

**Qué pasé.** `openai/gpt-oss-120b` gastó **4.441 tokens de salida** para
devolver **874 caracteres** de texto: casi todo se fue en razonamiento
interno, que Groq cuenta y no devuelve. El JSON con el contenido del archivo
llegaba cortado a la mitad y el trabajo se perdía entero.

**Regla.** Para salida estructurada —JSON, archivos, parches— usá un modelo
directo, no uno de razonamiento. `llama-3.3-70b-versatile` sirve. Y si el
formato depende de que la respuesta llegue completa, dejá margen de tokens.

---

## 11. Desplegar sin mirar la cuota de la región

**Qué pasé.** Desplegué a `southamerica-east1` porque es la más cerca. Cloud
Build armó el contenedor entero —varios minutos— y recién ahí falló con
«Project failed to initialize in this region due to quota exceeded».

**Regla.** `us-central1` es la que menos sorpresas da.

---

## 12. Prometer que otro camino era más corto

**Qué pasé.** Ante una traba de Google, propuse Vercel diciendo que era más
rápido. No lo era: arrancaba de cero y terminaba contra la misma pared, porque
el cuello nunca fue el proveedor sino el último tramo de cualquier despliegue.

**Regla.** Antes de proponer cambiar de plataforma, preguntate si el problema
es de la plataforma o del paso. Cambiar de nube no saltea una autorización.

---

## 13. Leer el repositorio archivo por archivo

**Qué pasé.** Buscaba cada cosa abriendo archivos y encadenando `grep`,
quemando contexto de Sergio en cada búsqueda, teniendo el grafo al lado.

**Regla.** Está arriba de todo en `AGENTS.md` y es obligatoria: **primero
Graphify**. Ver la sección «Cómo buscar en este repositorio».
