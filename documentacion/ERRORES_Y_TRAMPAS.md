# Errores cometidos y trampas del terreno

Lista honesta de cosas que salieron mal, para que el próximo agente no las
repita. No es una lista de curiosidades: cada una costó horas o dinero.

Está ordenada por lo que más caro sale.

---

## 1. Buscar el cerco de código antes de intentar leer el JSON

**Qué pasé.** `AdaptadorModeloDirecto._leer_json` sacaba los cercos de código
**antes** de probar si la respuesta ya era JSON:

```python
cerco = re.search(r"```(?:json)?\s*(.+?)```", limpio, re.DOTALL)
```

El agente devuelve `{"archivos": [{"ruta": "README.md", "contenido": "..."}]}`,
y adentro de `contenido` viaja el archivo entero. Casi todo README trae un
bloque de comandos. Ese `re.search` **no busca el envoltorio de la respuesta:
busca el primer cerco que haya en cualquier lado**, y se llevaba el bloque de
adentro del README. Medido: la respuesta era JSON válido de 2.488 caracteres,
y lo que se intentaba parsear era `"\npip install -r requirements.txt\n"`.

Todo trabajo de documentación fallaba, siempre, en dos segundos.

**Lo caro no fue el bug: fue el diagnóstico.** Como la falla no quedaba
escrita en ningún lado (ver la trampa 2), se dedujo el problema de los
síntomas indirectos y se anotaron en este cuaderno dos causas que no eran, y
en el hilo de continuidad un bloqueo que no existía.

**Regla.** Probá el texto **tal cual** primero: la respuesta correcta ya es
JSON. Recién si no parsea, sacá el envoltorio —y sólo si envuelve la respuesta
entera, con el regex anclado en `^` y `$`—, y después probá de la primera
llave a la última. Nunca busques una marca de formato en el medio de un texto
que contiene archivos: el archivo también tiene marcas de formato.

---

## 2. Tragarse las fallas del agente

**Qué pasé.** `NodoQuantum` no capturaba las excepciones del ejecutor. Cuando
el agente fallaba, la excepción subía, el trabajo quedaba reservado y la
reserva vencía sola. En la base no quedaba **nada**: ni motivo, ni evento, ni
rastro. Un trabajo agotó sus cinco intentos sin que se pudiera saber por qué.

**Lo que hice mal encima.** Le pedí tres veces a Sergio que me pegara la
salida de su terminal, en vez de hacer que el sistema registrara su propia
falla. Eso es tirarle el trabajo de diagnóstico al usuario.

**Regla.** Si algo puede fallar en una máquina que no es la tuya, tiene que
dejar el motivo escrito donde se pueda leer después. `nodo.py` publica el
rechazo con el motivo, y `ceo_departamental.py` lo manda con
`quantumcore.rechazar_trabajo`.

**Y no alcanzó, porque la escritura no escribe.** El 16 de agosto se
comprobó que `rechazar_trabajo` **nunca** llega a guardar nada cuando lo
llama el CEO departamental. Exige esto:

```sql
where t.id = p_trabajo_id and r.huella_token = p_huella_token
  and r.nodo_id = p_nodo_id and r.estado = 'activa' and r.vence_en > now()
```

El CEO corre sin nodo, así que manda `p_nodo_id = NULL`, y la reserva
también se creó con `nodo_id` nulo. En SQL `NULL = NULL` **no es verdadero,
es nulo**: la fila nunca coincide. La función devuelve `false` sin levantar
excepción, `_uno` no mira el booleano, y el motivo queda sólo en la pantalla
de quien lo corrió. Es exactamente lo que esta trampa venía a evitar.

Por eso cinco trabajos gastaron sus cinco intentos sin dejar un solo rastro
del porqué. En la base sólo se ven cinco `trabajo.reservado` y ningún
rechazo. `completar_trabajo` no tiene esa compuerta —autoriza por huella
sola—, así que la entrega sí funciona: falla únicamente el camino del error.

**Regla de verdad.** Una función que puede negarse en silencio devolviendo
`false` **tiene que ser mirada por quien la llama**. Y una prueba de que
«las fallas quedan escritas» sólo vale si se leyó la fila desde la base
después de provocar una falla real. Ver el estado de este arreglo en
`ESTADO_ACTUAL_Y_CONTINUIDAD.md`.

---

## 3. Una verificación que se borraba a sí misma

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

## 4. Leer una variable de entorno donde no existe todavía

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

## 5. Traer una biblioteca de tipos entera para arreglar dos errores

**Qué pasé.** `next build` no compilaba por `worker/index.ts` y `db/index.ts`,
que usan tipos de Cloudflare. Instalé `@cloudflare/workers-types` y lo puse en
`tsconfig.json`. Eso **reemplaza los tipos del navegador**: de golpe
`r.json()` devolvía `unknown` y rompió los componentes del panel.

**Regla.** Antes de traer un paquete de tipos, mirá qué reemplaza.
`tipos-cloudflare.d.ts` declara lo mínimo en veinte líneas y no pisa nada.
Ojo: un archivo `.d.ts` con `import` o `export` deja de ser global y sus
declaraciones no aplican.

---

## 6. Bajarle el contador de intentos a un trabajo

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

## 7. Devolver un trabajo a `pendiente` sin liberar su reserva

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

## 8. Creerle a `row_to_json` sobre una función que devuelve un tipo compuesto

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

## 9. Un `$` adentro de `.env.local`

**Qué pasé.** La clave del panel era `$Ergio1993`. Vite expande `$Ergio1993`
como el nombre de otra variable, que no existe, así que **el secreto llegaba
vacío**. El candado parecía no funcionar cuando en realidad no había clave.

**Regla.** Todo valor con `$` va entre comillas simples.
`iniciar_panel.py` ya lo hace al generar el archivo, pero si editás a mano,
acordate.

---

## 10. `Python-urllib` está en la lista negra de Cloudflare

**Qué pasé.** El adaptador de proveedores en Python recibía `403` de Groq con
`browser_signature_banned`. Perdí un rato buscando el problema en la clave.
**La clave estaba bien: rechazaban al cliente por su firma HTTP.**

**Regla.** Todo cliente HTTP propio se anuncia con `User-Agent`. El del panel
en TypeScript nunca tuvo el problema porque `fetch` manda uno.

---

## 11. Culpar al modelo de un bug propio

**Qué pasé.** Esta entrada decía que `openai/gpt-oss-120b` gastaba el
presupuesto en razonamiento interno y devolvía el JSON «cortado a la mitad»,
y mandaba cambiar de modelo. **Era mentira, y estuvo escrita acá haciendo
daño**: el 16 de agosto se midió el mismo modelo con la misma consigna y
devolvió `finish_reason=stop`, 2.249 tokens de salida y un JSON entero y
válido de 2.488 caracteres. Nunca estuvo cortado. Lo que fallaba era nuestro
parseo (trampa 1).

`llama-3.3-70b-versatile` «funcionaba» sólo por casualidad: escribía READMEs
sin bloques de comandos, así que no disparaba el bug del cerco.

**Regla.** Antes de anotar «el modelo se porta mal», mirá `finish_reason` y
el largo de la respuesta. Si dice `stop` y el texto está completo, el
problema es tuyo. Un diagnóstico equivocado en este cuaderno cuesta más caro
que el bug, porque el que venga después lo cree.

Lo que sí quedó comprobado y sigue valiendo: Groq cuenta los tokens de
razonamiento y no los devuelve, así que para salida estructurada conviene
dejar margen holgado de tokens. `maximo_tokens` está en 24.000 por eso.

---

## 12. Desplegar sin mirar la cuota de la región

**Qué pasé.** Desplegué a `southamerica-east1` porque es la más cerca. Cloud
Build armó el contenedor entero —varios minutos— y recién ahí falló con
«Project failed to initialize in this region due to quota exceeded».

**Regla.** `us-central1` es la que menos sorpresas da.

---

## 13. Prometer que otro camino era más corto

**Qué pasé.** Ante una traba de Google, propuse Vercel diciendo que era más
rápido. No lo era: arrancaba de cero y terminaba contra la misma pared, porque
el cuello nunca fue el proveedor sino el último tramo de cualquier despliegue.

**Regla.** Antes de proponer cambiar de plataforma, preguntate si el problema
es de la plataforma o del paso. Cambiar de nube no saltea una autorización.

---

## 14. Leer el repositorio archivo por archivo

**Qué pasé.** Buscaba cada cosa abriendo archivos y encadenando `grep`,
quemando contexto de Sergio en cada búsqueda, teniendo el grafo al lado.

**Regla.** Está arriba de todo en `AGENTS.md` y es obligatoria: **primero
Graphify**. Ver la sección «Cómo buscar en este repositorio».

---

## 15. Escribir un adaptador de CLI sin instalar la CLI

**Qué pasé.** Iba a escribir `AdaptadorCodex` copiando la forma de
`AdaptadorClaudeCode`, adivinando la sintaxis de `codex exec` de memoria. Antes
de escribir una línea, se instaló el binario real (`npm install -g
@openai/codex`) y se lo corrió. Dos cosas que la documentación no
iban a delatar:

1. En Windows, `npm install -g` deja un shim `.cmd`, no un `codex.exe` a
   secas. `subprocess.run(["codex", ...])` sin shell no lo encuentra —
   `CreateProcess` no prueba las extensiones de `PATHEXT` como sí hace una
   shell—. Usar `shell=True` para esquivarlo estaba descartado: el texto no
   confiable de la petición pasaría por un intérprete de comandos. Se
   resuelve con `shutil.which()` antes de invocar, que sí respeta
   `PATHEXT` sin necesitar shell.
2. `--sandbox` y `--approve-for-me` son mutuamente excluyentes en el
   binario real —`--approve-for-me` ya fija el sandbox de escritura por su
   cuenta—. Pasar los dos juntos hace que el CLI corte con «cannot be used
   with». Ninguna prueba con `subprocess.run` simulado lo iba a encontrar,
   porque el simulador no tiene un parser de argumentos real adentro.

De regalo: correr la prueba real contra la cuenta con la cuota agotada de
Sergio no salió gratis en el sentido de tiempo, pero tampoco costó nada en
dólares —el pedido nunca llegó a completarse, cortó en el propio límite— y
dejó, además, la forma exacta del error de cuota agotada para que el
adaptador la reconozca en vez de romperse con ella.

**Regla.** Si la herramienta existe para instalarse, instalala y correla.
Un simulador de `subprocess.run` prueba que tu código reacciona bien a una
forma de respuesta que vos mismo inventaste; no prueba que esa forma sea
real. Esto es la misma regla de la trampa 1, aplicada a una CLI en vez de a
un modelo de lenguaje.

---

## 16. Un agente de servicio sin `usuario_id` nunca autoriza

**Qué pasé.** Iba a llenar `nodos` y `capacidades` para que
`agente_servicio_autorizado` dejara de usar el «rodeo» de la huella de
reserva. Antes de escribir nada se leyó la función y el alta del agente:

```sql
-- agente_servicio_autorizado
where a.usuario_id = p_usuario_id  and a.tipo = 'servicio' ...
```

```sql
-- registrar_departamento, el alta del CEO de servicio
insert into quantumcore.agentes (departamento_id, codigo, nombre, tipo, rol, estado)
values (..., 'servicio', 'ceo_departamental', 'activo');  -- sin usuario_id
```

El CEO de servicio se crea **sin `usuario_id`**, y el proceso corre sin
usuario de Supabase Auth. `a.usuario_id = p_usuario_id` queda como
`NULL = NULL`, que en SQL no es verdadero, es nulo: la fila nunca matchea y
la función devuelve `NULL` siempre. Llenar las tablas no servía de nada.

**Lo caro no fue el bug: fue la tentación de construir sobre un camino
muerto.** El plan daba por hecho que «sólo faltaba llenar las tablas», y no
era cierto: faltaba decidir qué identidad hay detrás del nodo.

**Regla.** Antes de construir para que una función «funcione», leé la función
y el código que inserta los datos que la alimentan. Si la columna de
autorización no puede matchear (`NULL = NULL`), no es un problema de datos
faltantes: es un problema de identidad. Esto es la trampa 2 con otra columna.

**Decisión tomada (18/08):** diferir. El rodeo por huella de reserva ya
funciona y es correcto para un CEO sin usuario de Auth; `nodos`/`capacidades`
son infraestructura de multi-nodo y se retoman con una identidad real detrás.

---

## 17. Convertir un error del servidor en «lista vacía» borra la verdad

**Qué pasó.** El chat cargaba `/v1/conversaciones`, leía el JSON sin comprobar
el estado HTTP y hacía `setTurnos(d.turnos ?? [])`. Ante una sesión vencida, el
servidor respondía `401 {"error":"no_autorizado"}`; como no había `turnos`, la
interfaz mostraba una conversación vacía. Los guardados y «Limpiar» también se
lanzaban sin esperar ni comprobar la respuesta. Cambiar de área desmontaba el
chat y disparaba nuevamente ese camino, por eso parecía que la charla se había
borrado.

**Regla.** Una colección vacía es un dato válido, no el valor por defecto de un
error. Comprobar `response.ok`, conservar el estado visible ante fallos y
esperar confirmación del servidor antes de afirmar que se guardó o eliminó.
Los componentes con trabajo en curso no deben desmontarse por una navegación
visual si al volver dependen de una recarga remota.

---

## 18. Un `except` ancho sobre una métrica esconde que la métrica no existe

**Qué pasó.** `registrar_costo` nunca escribió una fila. La firma de la base
declara `uuid`, `numeric` y `bigint`; psycopg mandaba `unknown` para los
textos, `double precision` para el importe y `smallint` para los enteros
chicos, así que Postgres no resolvía la sobrecarga y devolvía
`UndefinedFunction`. Como el llamado está envuelto en un `except Exception`
—correcto: un trabajo ya entregado no se arriesga por una métrica— el fallo
salía por pantalla y nadie lo leía. La tabla `costos` quedó vacía durante toda
la Fase 6 mientras el plan la daba por hecha.

La prueba que lo cubría mockeaba la conexión, así que verificaba la forma de
la consulta pero nunca los tipos. Es la trampa 15 otra vez: un simulacro no
prueba que la base acepte lo que le mandás.

**Regla.** Cuando un llamado se traga sus errores a propósito, la prueba tiene
que fijar el contrato que el simulacro no puede ver —acá, que la consulta
lleve los casts explícitos—. Y toda función nueva de la base se ejercita una
vez contra la base real antes de darla por conectada: si la tabla que debería
llenarse está en cero, no está conectada.

---

## 19. El archivo de la migración no es la verdad: producción lo es

**Qué pasó.** Para agregarle un parámetro a `delegar_como_dominus` había que
reescribir la función entera —Postgres no deja sumar un argumento sin
recrearla—. Se copió el cuerpo del archivo `20260815030000` y se aplicó. La
función quedó rota: ese archivo decía `r.prefijo_rama` y la columna real
siempre se llamó `prefijo_rama_autorizado`. El archivo del repositorio y lo
aplicado en producción habían divergido en algún momento, y nadie lo notaba
porque la función andaba.

Se descubrió a los treinta segundos, al verificar contra la base. Si no se
hubiera verificado, la delegación desde el chat habría quedado muerta sin que
ninguna prueba lo dijera: las del panel mockean la base.

**Regla.** Antes de recrear una función a partir de un archivo de migración,
comprobar el cuerpo que está vivo (`pg_get_functiondef`) o al menos que cada
tabla y columna que menciona exista. Un archivo aplicado hace semanas es un
documento histórico, no el estado. Y toda migración que reemplaza algo que ya
funcionaba se ejercita contra la base real en la misma sesión, no en la
siguiente.

---

## 20. Arreglar el síntoma esconde la causa: el chat nunca guardó nada

**Qué pasó.** La trampa 17 arregló que la interfaz tratara un error del
servidor como «historial vacío». El arreglo era correcto y necesario, pero se
quedó ahí: nadie preguntó **por qué** el servidor devolvía un error.

La causa estaba tres capas más abajo. `quantumcore.conversaciones` se creó sin
un solo `GRANT`, y sus tres funciones son `security invoker`, así que corren
con los privilegios de quien llama —`service_role` desde el panel—. PostgREST
devolvía `42501 permission denied for table conversaciones`, que
`lib/servidor/supabase.ts` traduce a 403.

O sea: el historial de Dominus **nunca se pudo leer ni escribir** desde que
existe la persistencia de conversaciones. Con el síntoma tapado, el sistema
se veía sano: mostraba una conversación vacía, que es exactamente lo que se
espera de un chat nuevo.

El barrido mostró cuatro tablas más en la misma situación —`commits`,
`ramas`, `verificaciones`, `eventos_github`—. Esas no se notaban porque el
webhook entra por `github_webhook_de_app`, que es `security definer`.

**Regla.** Cuando se arregla una interfaz para que tolere un error, hay que
ir a ver de dónde sale ese error el mismo día. Un síntoma tapado con una
lista vacía es indistinguible de un sistema sano.

Y toda tabla nueva de `quantumcore` necesita su `grant ... to service_role`
en la misma migración que la crea, salvo que todas sus funciones sean
`security definer`. Se comprueba con:

```sql
select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'quantumcore' and c.relkind = 'r'
  and not has_table_privilege('service_role', c.oid, 'SELECT');
```

---

## 21. Verificar el resultado y creer que verificaste el mecanismo

**Qué pasó.** Se puso aislamiento por rama en los adaptadores de CLI: cada
agente tenía que trabajar en su propio `git worktree` y confirmar ahí. Se
delegó un README de prueba, se miró el repositorio, y estaba: rama creada,
commit hecho, árbol limpio. Se dio el mecanismo por bueno.

No lo era. `EjecutorDeAgente._carga` **envuelve** el control antes de
entregárselo al adaptador:

```python
return {"control": control, "contenido_no_confiable": ..., "fuentes": ...}
```

El adaptador buscaba `control["rama"]` y la rama estaba en
`control["control"]["rama"]`. Nunca la encontraba, así que **saltaba el
espacio aislado entero** y corría sobre el árbol de trabajo de Sergio.

El README había terminado en su rama porque a Codex se le pide la rama
además en el texto de la petición, y esa vez obedeció. El trabajo siguiente
no obedeció, y recién ahí se vio.

**Lo caro no fue el bug: fue haberlo declarado arreglado.** Durante horas se
creyó que había aislamiento. Si los cuatro CEO hubieran corrido en paralelo
en ese estado, se habrían pisado el árbol entre ellos y el trabajo del
usuario en el medio.

**Regla.** Un resultado correcto no prueba que el mecanismo funcione: prueba
que esa vez salió bien. Si el agente puede llegar al mismo resultado
obedeciendo una instrucción del prompt, verificar el resultado no distingue
entre «el sistema lo garantizó» y «el modelo hizo caso». Para saberlo hay que
observar el mecanismo —que el worktree se haya abierto— y no su efecto.

Es la trampa 8 con otra cara: no preguntes qué devolvió, preguntá qué quedó
escrito. Acá hay que ir un paso más: preguntá **quién** lo escribió.

---

## 22. Un trabajo sin commit marcado como completado

**Qué pasó.** Se delegó una auditoría a Inteligencia Interna. El CEO informó
`COMPLETADO`, la base guardó `estado='completado'` con `avance={}`, y no
existía el archivo pedido, ni un commit, ni nada en el árbol. El agente
corrió, contestó que sí, y no escribió una línea.

`confirmar_lo_que_haya` ya se negaba a hacer un commit vacío —eso estaba
bien—, pero devolver `None` no alcanzaba: el adaptador informaba `completada`
igual y el trabajo se cerraba como hecho.

Es la primera advertencia del `CLAUDE.md` en estado puro: un fallo tapado se
ve igual que un sistema sano. Una cola llena de trabajos «hechos» que no
existen es peor que una cola de fallos, porque nadie los vuelve a mirar.

**Regla.** Un trabajo que pidió una rama y no dejó commit **no está
terminado**. Los cuatro adaptadores devuelven `fallida` con motivo
`sin_cambios`. Y toda promoción a un estado final se decide por lo que quedó
escrito, nunca por lo que el agente dijo de sí mismo.

---

## 23. El gancho de git corriendo dentro de la infraestructura

**Qué pasó.** Delegar cualquier trabajo sobre QuantumCore fallaba con
`ErrorDeEspacio: git worktree no terminó a tiempo`. El límite es de 120 s y
`git worktree add` sobre 280 archivos versionados no puede tardar eso.

`git worktree add` dispara `post-checkout`, y en este repositorio ese gancho
**reconstruye el grafo de Graphify entero**: 1.408 nodos, 5.612 relaciones.
Medido: 25 s con la máquina libre, más de 120 s con un agente trabajando al
lado. Cada espacio de trabajo que abría un CEO recalculaba el grafo.

**Regla.** Un worktree que abre el sistema para trabajar es infraestructura,
no un checkout de Sergio. Va con `-c core.hooksPath=/dev/null`. Los ganchos
existen para lo que hace una persona; dispararlos por cada operación interna
multiplica su costo por la cantidad de agentes. Bajó de 25 s a 0,7 s.

---

## 24. La página de códigos del sistema comiéndose la salida del agente

**Qué pasó.** El CEO de la Fábrica falló con:

```
UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d
AttributeError: 'NoneType' object has no attribute 'splitlines'
```

El segundo error es consecuencia del primero. `subprocess.run(text=True)` sin
`encoding` decodifica con la página de códigos del sistema —cp1252 en
Windows—, el hilo lector muere al primer byte que no sabe leer,
`proceso.stdout` queda en `None`, y quien lo parsea revienta con un error que
no menciona la codificación por ningún lado. El byte era el `0x9d` de una
comilla tipográfica que escribió el agente.

Lo caro: `adaptador_aws_cli.py` **ya tenía la cura** desde que Bedrock moría
con emojis, con su comentario y todo. Nunca se aplicó a los otros tres
adaptadores. Los tres caminos de delegación —codex, claude-code, harness—
estaban rotos por lo mismo, y el diagnóstico hubo que hacerlo de cero.

**Regla.** Todo `subprocess.run` que lea texto de otro programa lleva
`encoding="utf-8", errors="replace"`. Y cuando se arregla una trampa en un
adaptador, hay que preguntarse en el momento cuáles de sus hermanos tienen la
misma herida: se buscan con un `grep` y se curan juntos, o el próximo la
vuelve a pagar entera.

---

## 25. Recortar el presupuesto de tokens en una prueba de vida

**Qué pasó.** La herramienta que mide qué proveedor responde le mandaba a
cada uno una pregunta mínima con `maximo_tokens=32`. La idea era «prueba
barata». La cuenta `gemini-vps` figuró rota durante toda una tanda de
medición, con el motivo «respuesta sin texto».

No estaba rota. Los modelos con razonamiento gastan el presupuesto pensando y
devuelven texto vacío si es chico. Con el tope sacado responde en 2,7 s. Por
poco se descarta un proveedor sano por un número inventado —el 32 no salía de
ningún lado, lo puso quien escribió el script.

**Regla.** Una prueba de vida no ahorra nada recortando la respuesta: la
pregunta ya es de veinte tokens. Un tope corto no abarata, hace fallar en
falso. Y un número que no sale de ninguna medición no debería estar en el
código.

---

## 26. Un catálogo de modelos envejece sin avisar

**Qué pasó.** Cuatro proveedores figuraban rotos y ninguno lo estaba por su
culpa:

- Los `:free` de OpenRouter del catálogo —`meta-llama/llama-3.3-70b-instruct:free`,
  `deepseek/deepseek-chat-v3.1:free`— daban 404: **no existen**. Se habían
  supuesto por el nombre. Los 21 gratis reales salen de `GET /v1/models`
  filtrando precio 0, y tienen otros nombres.
- Los Gemini 2.5 devolvían 404 con el mensaje de Google diciendo que ya no se
  entregan a claves nuevas y que hay que usar los 3.x.
- Los ids de Bedrock cambian **por cuenta**: los que una tenía concedidos con
  perfil `us.` daban `AccessDenied` en otra, que sólo aceptaba los pelados.
- Cerebras listaba dos modelos y ninguno de los cuatro que anunciaba su sitio.

**Regla.** Un catálogo de modelos escrito a mano es un documento histórico,
igual que un archivo de migración (trampa 19). Antes de declarar roto un
proveedor, pedirle su lista de modelos y comparar. Y lo que rota seguido
—qué hay gratis— no se fija en el código: se declara en el entorno, como ya
hacen `omniroute` y `bynara`.

Corolario del mismo día: Cloudflare devuelve `403 error 1010` a un cliente
sin `User-Agent`. Es la trampa 10 otra vez, y se volvió a pagar por consultar
una API con `urllib` a mano en vez de usar el adaptador que ya la respeta.

---

## 27. La prueba pasa en la máquina que mete el defecto

**Qué pasó.** Un CEO escribió `herramientas/preparar_vm_oracle.sh` en su rama.
El blob del commit estaba en LF limpio, cinco pruebas en verde, todo perfecto.
Se copió a la VM de Oracle y murió en la línea 7:

```
/tmp/preparar_vm_oracle.sh: line 7: $'\r': command not found
/tmp/preparar_vm_oracle.sh: line 8: set: pipefail: invalid option name
```

El guion no tenía nada malo. Lo rompía el repositorio al sacarlo: se trabaja
con `core.autocrlf=true` en Windows y no había `.gitattributes`, así que git
convertía el archivo a CRLF en el checkout. Llegaba a Linux con un retorno de
carro por línea, y bash lo leía como parte del comando. El error no nombra la
codificación ni el final de línea: dice que no encuentra un comando `\r`.

Lo peor: **las cinco pruebas pasaban porque corrían en la misma máquina que
metía el defecto.** `bash -n` en Git Bash tolera el CRLF. El fallo sólo se ve
cuando el archivo cruza a la máquina de destino, que es justo donde no había
prueba.

**Regla.** Todo lo que un intérprete de Linux vaya a leer —`.sh`, `.service`,
`Dockerfile`, `.env`— se declara `text eol=lf` en `.gitattributes`, y una
prueba lo lee del disco en bytes y falla si encuentra `\r\n`. Una prueba que
corre en la máquina de origen no prueba el destino: para eso hace falta mirar
los bytes, no la sintaxis.

---

## 28. El artefacto generado ensucia el árbol y disfraza el trabajo vacío

**Qué pasó.** Se delegó un arreglo a un CEO sobre una base que no tenía el
archivo a tocar —error aparte, ver trampa 21 sobre verificar la base—. El
agente no encontró el archivo y no escribió una línea. Aun así el trabajo se
cerró como `COMPLETADO`, con un commit que sólo tenía `graphify-out/`
regenerado.

`confirmar_lo_que_haya` ya se negaba a hacer un commit vacío (trampa 22). Pero
miraba `git status --porcelain` entero, y el watcher de Graphify regenera
`graphify-out/` en cuanto cambia cualquier cosa: el árbol **nunca** queda
limpio, aunque el agente no haya hecho nada. «Hay cambios» dejó de significar
«el agente trabajó».

Y arrastrar ese grafo al commit tenía su segunda cara: al reintegrar la rama,
`graphify-out/graph.json` chocaba con el de la base y había que resolver un
merge a mano de 26.000 líneas de artefacto generado.

**Regla.** Un artefacto que se regenera solo no cuenta como trabajo. Al
decidir si el agente hizo algo, se excluye `graphify-out/` del estado
(`:(exclude)graphify-out`); si es lo único que cambió, es `sin_cambios`. Y no
se confirma nunca: el grafo se reconstruye en el repositorio principal, no en
el worktree del agente. Vale para cualquier salida generada que viva en el
árbol.

---

## 29. El nodo miraba si el ejecutor lanzó, no lo que informó

**Qué pasó.** El adaptador detectaba bien el fallo: Codex sin cuota devolvía un
evento `turn.failed`, y el adaptador respondía `estado="fallida"` con su
motivo. Pero el nodo lo cerraba como `completado` igual.

`NodoQuantum.ejecutar_un_ciclo` tenía dos caminos: si el ejecutor lanzaba una
excepción, `fallido`; si no lanzaba, `completado`. Nunca miraba el campo
`estado` que el resultado traía adentro:

```python
resultado = self._ejecutor.ejecutar(trabajo)   # {"estado": "fallida", ...}
self._cliente.publicar_resultado(trabajo, resultado)
return ResultadoDeCiclo("completado", trabajo_id)   # ignora resultado["estado"]
```

Un fallo limpio —el agente informó que falló, sin reventar el proceso— se veía
idéntico a un éxito. Toda la cadena de guardias de abajo (trampas 22 y 28)
detectaba el `sin_cambios` correctamente, y el nodo tiraba esa señal a la
basura en el último paso.

**Regla.** «No lanzó excepción» no es «tuvo éxito». Un contrato que devuelve un
estado se honra: si el estado dice `fallida`, es un fallo con su motivo, igual
que una excepción. La verificación no termina en la capa que produce la señal;
termina en la que la escribe.

---

## 30. Un agente sin cuota no falla ruidoso: entrega nada

**Qué pasó.** Dos delegaciones seguidas a Codex no escribieron una línea. No
había error de instalación, ni de prompt, ni de permisos: la suscripción de
ChatGPT estaba agotada. Corriendo la invocación exacta del adaptador a mano
apareció el motivo, que hasta entonces quedaba tapado:

```
error      | "You've hit your usage limit. Upgrade to Pro..."
turn.failed
```

El agente arranca, el turno falla al instante por cuota, y no toca ningún
archivo. Visto desde la cola —antes de arreglar la trampa 29— era un trabajo
`completado` con `avance = {}` y sin commit: la firma exacta de un agente sin
nafta.

**Regla.** Cuando una delegación no deja nada escrito, antes de sospechar del
código, correr la invocación real del agente y leer sus eventos: la falla por
cuota vive ahí, no en el estado del trabajo. Y un CEO que depende de una sola
suscripción tiene un único punto de falla; por eso el trabajo de código se
reparte a ejecutores con nafta propia —OpenCode con modelos gratis, o un
`modelo` por API— en vez de apoyarse siempre en la misma cuenta.

---

## 31. Una sonda de modelo no es una sesión de trabajo

**Qué pasó.** Para comprobar si un proveedor respondía se lanzó una sonda
desde la raíz federada. OpenCode cargó las instrucciones de Dominus, skills,
memoria y contexto del proyecto antes de pedir una respuesta de cinco tokens.
La llamada terminó enviando casi 39.000 tokens de entrada para contestar una
palabra. Repetir eso por cada modelo convierte una prueba de disponibilidad en
una quema de cuota y créditos.

**Regla.** Toda certificación de proveedor o modelo se ejecuta desde un
directorio vacío y con un perfil de sonda: sin `AGENTS.md`, `CLAUDE.md`,
Graphify, memoria, plugins, MCP, herramientas, LSP ni historial. El prompt es
mínimo, la salida está limitada y hay tiempo máximo externo. Primero se prueba
el transporte directamente y en paralelo; después se valida con OpenCode sólo
una muestra representativa de los modelos aprobados. El contexto completo se
entrega únicamente al worker ya elegido para una actividad real.
