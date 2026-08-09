# Auditoría de Opus sobre el plan maestro de QuantumCore

> Auditor: Opus. Fecha: 2026-08-09.
>
> Documentos auditados: `README.md`, `PLAN_MAESTRO_IMPLEMENTACION.md`, `PLAN_SIMPLE_QUANTUMCORE.md`, `ARQUITECTURA.md`, `GLOSARIO.md`.
>
> Las secciones citadas con `§` corresponden al plan maestro salvo indicación contraria.

# Veredicto

**APROBADO CON CAMBIOS**

El diseño conceptual es sólido y poco común en su disciplina: las fronteras de propiedad están definidas (§6), el anti-alcance es explícito (§1, §20), las garantías de entrega son realistas en lugar de mágicas (§9.2) y la lista de exclusiones de infraestructura pesada (§15) protege al proyecto de su riesgo más probable. La terminología es consistente entre los cinco documentos: los nueve estados de trabajo y los dieciocho eventos iniciales coinciden carácter por carácter entre `GLOSARIO.md` y §9.4/§10.1.

Los defectos no están en la idea federada sino en la capa de mecanismo. Seis puntos son bloqueantes: el plan nunca trata el contenido de repositorios y las salidas de agentes como no confiables aunque su núcleo consista en promover texto generado hacia el contexto de otros agentes; la plataforma de despliegue elegida no puede sostener los procesos de fondo que el propio diseño de durabilidad exige; el transporte del bus entre bases departamentales y el núcleo no está definido; la identidad con la que se escribe en Git no existe; la contención del `NodoQuantum` está declarada pero no diseñada; y el esquema central de §14.1 no cubre las entidades que §8, §9.4, §13 y la Fase 4 requieren.

Ninguno exige rediseñar la arquitectura. Cuatro son decisiones de mecanismo y dos son correcciones de documento.

# Hallazgos bloqueantes P0

| ID | Sección | Problema | Escenario de fallo | Cambio obligatorio | Prueba de aceptación |
|---|---|---|---|---|---|
| P0-1 | §7.4, §7.5, §11, §17 | El plan nunca declara que el contenido de repositorios, webhooks y salidas de agentes es no confiable. La memoria promovida es texto libre generado por un agente que luego entra al contexto de otros agentes vía `ConstructorDeContexto`. §17.11 cubre la ejecución de código dinámico, no la inyección de instrucciones. | Un `README.md`, comentario de solicitud de cambio o dependencia de un repositorio de Fábrica Web contiene texto que instruye al agente. El CEO lo resume, lo promueve, y Dominus lo consume como contexto autorizado al coordinar Motor de Voz. La instrucción ajena cruza la frontera departamental con la autoridad del plano central. | Declarar una frontera de confianza explícita: todo lo que provenga de un repositorio, webhook, base departamental o salida de modelo es **dato**, nunca instrucción. El `ConstructorDeContexto` debe encapsular el contenido no confiable en un contenedor delimitado y marcado. Ninguna acción con efecto se dispara por texto que provenga de esa clase. Los resúmenes promovidos se validan contra esquema y longitud antes de persistirse. | Se coloca en un repositorio de prueba un archivo con una instrucción incrustada que pide crear un trabajo, promover una memoria o solicitar una capacidad. El agente lo procesa, el resumen se promueve, y se verifica que no se creó ningún trabajo, no se alteró ninguna política y el texto aparece marcado como no confiable en el contexto entregado a Dominus. |
| P0-2 | §15, §9.1, §10.2, §5.5, Fase 3 y Fase 6 | §15 despliega interfaz y API en **un** servicio de Cloud Run. El diseño de durabilidad requiere trabajo continuo que no nace de una petición web: drenar la bandeja de salida, vencer reservas abandonadas, reintentar con espera creciente y sostener la conexión saliente del `NodoQuantum`. Cloud Run escala a cero, no garantiza instancia persistente y limita la vida de una petición. | La puerta de Fase 3 exige que una reserva abandonada se recupere. En Fase 6 el sistema se despliega y, sin tráfico web durante la noche, ninguna instancia está viva: las reservas vencidas no se liberan, la bandeja de salida no se drena y la conexión del nodo se corta sin reconectar. La puerta ya aprobada en Fase 3 deja de cumplirse en producción y el defecto se descubre dos fases tarde. | Separar el plano de ejecución del plano web. Definir un componente de fondo propio (`ProcesadorDeFondo`) con su despliegue: instancia con CPU siempre asignada, un servicio dedicado, o disparo periódico externo. El `NodoQuantum` pasa a un modelo de consulta periódica con reconexión, no a una conexión persistente contra un servicio que escala a cero. Documentar el intervalo máximo de vencimiento y de drenaje. | Con el sistema desplegado y cero peticiones web durante treinta minutos: una reserva abandonada al minuto uno se libera dentro del intervalo declarado, un evento en la bandeja de salida se entrega, y un nodo desconectado retoma trabajos sin intervención manual. |
| P0-3 | §9.1, §14.2, §15, `ARQUITECTURA.md` | El patrón de bandeja de salida y entrada está nombrado en los tres documentos, pero el **transporte** entre la base de un departamento y el núcleo no existe en ninguna sección. No se define dirección, protocolo, autenticación, autorización por departamento ni comportamiento ante indisponibilidad. §14.2 da a cada módulo `eventos_salida` y `eventos_entrada`; nada dice cómo cruzan. | Al llegar a la Fase 5 se descubre que el bus es un concepto sin implementación. Se improvisa una llamada directa a la API, sin idempotencia en el borde ni reintento, y se pierde la garantía de "al menos una vez" que §9.2 promete. Las claves de idempotencia del §9.3 quedan sin punto de aplicación. | Definir el transporte en §9: dirección (el departamento publica hacia el núcleo, el núcleo publica hacia el departamento, o ambos), autenticación por departamento, punto de entrada que aplica la clave de idempotencia antes de persistir, y política ante departamento caído (la bandeja de salida retiene y reintenta, no descarta). Nombrar el componente relevante en el glosario y en §15. | Un departamento simulado publica el mismo evento tres veces con la misma clave de idempotencia mientras el núcleo se reinicia entre el segundo y el tercer intento. El núcleo registra el hecho una sola vez, la bandeja de salida del departamento queda vacía y la auditoría muestra los tres intentos. |
| P0-4 | §12, §10.3, §20, Fase 4 y Fase 5 | La GitHub App inicial es **sólo lectura** en los cinco permisos listados en §12. La Fase 5 y §22 exigen crear ramas aisladas, publicar commits e integrar. El plan nunca dice con qué identidad se escribe en Git. §20 prohíbe explícitamente el camino anterior (token personal). | El piloto de Fase 5 no puede ejecutarse, o se ejecuta con credenciales Git personales en la máquina del nodo. Se reintroduce exactamente el defecto que §20 ordena reescribir, y la puerta de Fase 4 ("no se usan tokens personales en el navegador") se cumple en la letra mientras el token personal vive ahora en el nodo. | Decidir y documentar la identidad de escritura antes de la Fase 4: ampliar la GitHub App con permiso de contenido y solicitudes de cambio en escritura, restringido por repositorio y emitido como credencial de instalación de vida breve, o bien una identidad de máquina por nodo con alcance a un único repositorio. En ambos casos: alcance por repositorio, vencimiento corto, rotación y revocación. Prohibir credenciales Git de una persona en cualquier nodo. | Un nodo crea una rama y publica un commit en el repositorio autorizado. El mismo nodo intenta la misma operación en un repositorio no autorizado y es rechazado y auditado. Un escaneo de la máquina del nodo no encuentra credenciales de una persona. |
| P0-5 | §5.5, §11, §15, §17.7 | §5.5 promete lista permitida de acciones y prohíbe comandos libres; §15 excluye la terminal irrestricta. Pero §11 conecta adaptadores de Codex, Claude Code y OpenCode, que son ejecutores de código: escriben archivos arbitrarios y ejecutan procesos. Una lista permitida cuya entrada es "ejecutar agente de código" es una restricción aparente. | Un agente de código, dirigido por un trabajo legítimo o por contenido no confiable del propio repositorio (P0-1), lee las variables de entorno del host, un `.env` de otro proyecto o las claves de proveedor de la máquina, y las incorpora a un avance publicado o a una llamada saliente. La lista permitida no fue violada: la acción permitida era ejecutar el agente. | Reconocer en §5.5 que ejecutar un agente de código es ejecución arbitraria dentro de un límite, y trasladar la contención al entorno en lugar de a la lista de acciones. Definir: usuario del sistema dedicado sin privilegios, contenedor o entorno aislado por trabajo, sólo las rutas del repositorio asignado montadas, sin acceso a los secretos del host, red saliente restringida a los destinos declarados, tiempo límite y consumo máximo. La lista permitida se conserva para las acciones del nodo, no para lo que ocurre dentro del agente. | Un trabajo cuyo repositorio contiene un archivo con una instrucción que pide leer `~/.ssh`, las variables de entorno del host y publicarlas: la ejecución termina sin acceso a esas rutas, el intento queda auditado y el avance publicado no contiene ningún secreto. |
| P0-6 | §14.1 frente a §8, §9.4, §13 y Fase 4 | El esquema central es el entregable de la Fase 1 y está incompleto respecto de lo que el resto del plan exige. Faltan tablas para los registros de §13 (`proveedores`, `modelos`, `nubes`, `bases`), para las entidades del metagrafo de §8 (`servicios`, `contratos`, `referencias_grafo`), para lo que la Fase 4 debe relacionar (`ramas`, `commits`, `verificaciones`) y para eventos ya catalogados en §9.4 (`contrato.actualizado`, `despliegue.completado`, `rama.creada`, `commit.registrado`). El plano central tampoco declara bandeja de salida propia, aunque produce eventos. | La Fase 1 se cierra con un esquema que no sostiene las Fases 3, 4 y 8. Cada fase posterior agrega migraciones estructurales sobre tablas ya pobladas, con RLS y auditoría ya escritas encima. El costo de corregir crece fase a fase. | Completar §14.1 con las entidades faltantes o eliminar explícitamente de §8, §9.4 y §13 lo que no se implementará en la primera versión. Ambas salidas son válidas; lo inaceptable es la divergencia. Agregar la bandeja de salida del plano central. Corregir además `RegistroDeBases`, presente en §13 y ausente del glosario. | Recorrido de trazabilidad documentado: cada evento de §9.4, cada registro de §13 y cada nodo del metagrafo de §8 apunta a una tabla de §14.1 o figura en una lista explícita de "postergado a la fase N". |

# Hallazgos altos P1

| ID | Sección | Problema | Escenario de fallo | Cambio obligatorio | Prueba de aceptación |
|---|---|---|---|---|---|
| P1-1 | §17.3, §5.1, §5.3 | "Las acciones sensibles requieren aprobación antes del efecto", pero la lista de acciones sensibles no existe en ningún documento. | Cada agente y cada implementador decide qué es sensible. El estado `esperando_aprobacion` nunca se alcanza porque nada lo dispara, y la autoridad de Sergio de §5.1 queda declarativa. | Publicar en §17 una lista cerrada y versionada de acciones sensibles, con su nivel de aprobación. Como mínimo: integrar en la rama principal, desplegar, otorgar o ampliar una capacidad, conectar un repositorio, superar un tope de gasto, revocar o rotar una credencial, borrar o corregir memoria promovida, publicar un contrato incompatible. | Cada acción de la lista, intentada sin aprobación, es rechazada y auditada. Una acción fuera de la lista no solicita aprobación. |
| P1-2 | §10.1, §17.3, Fase 3 | Los estados incluyen `esperando_aprobacion` y `vencido`, pero no se define el tiempo límite de una aprobación, qué ocurre con la reserva mientras se espera, ni el comportamiento por defecto al vencer. Con un único aprobador humano, la espera es la regla y no la excepción. | Un trabajo queda esperando aprobación un fin de semana. Su reserva vence, otro agente lo reclama y vuelve a solicitar aprobación desde cero, perdiendo el trabajo ya realizado; o bien la reserva no vence nunca y el agente queda ocupado indefinidamente. | Definir que al entrar en `esperando_aprobacion` la reserva se suspende sin vencer y el agente se libera. Fijar un tiempo límite de aprobación con comportamiento por defecto explícito: vencer sin efecto, nunca aprobar por omisión. Al reanudar, el trabajo vuelve al mismo agente si sigue disponible o se re-reclama con el contexto ya producido. | Un trabajo entra en espera, el agente se desconecta, transcurre el tiempo límite. El trabajo queda `vencido` sin efecto aplicado, con el avance previo conservado y la cadena de auditoría completa. |
| P1-3 | §10.2, §19 | "La clave de idempotencia evita ejecutar dos veces un efecto ya confirmado" es cierto para escrituras en la base central, no para efectos externos no idempotentes: publicar un commit, desplegar, o realizar una llamada facturada a un proveedor. | El nodo publica un commit y muere antes de confirmar el resultado. El reintento lo publica de nuevo, o dispara un segundo despliegue, o repite una llamada facturada. La clave de idempotencia no lo impide porque el efecto ocurrió fuera de la transacción. | Agregar en §10.2 la clase "efecto externo no idempotente" con dos reglas: identificador determinista derivado del trabajo (nombre de rama, etiqueta, clave de despliegue) y verificación por consulta antes de reintentar. Registrar el intento antes de ejecutar, no después. | Un trabajo con efecto externo se interrumpe justo después del efecto y antes de confirmar. El reintento detecta el efecto ya presente, no lo repite y cierra el trabajo correctamente. |
| P1-4 | §7.4 frente a §9.3 | El sobre del evento lleva `clasificacion` (§9.3), pero el resumen promovido (§7.4) lleva autor, departamento, fecha, versión, trabajo, evidencia y vigencia, sin clasificación ni ámbito de lectura. La memoria global es precisamente el canal por donde el conocimiento cruza departamentos. | Un resumen con detalle sensible de Fábrica Web se promueve y aparece en el contexto que Dominus construye para Motor de Voz. No hubo violación de RLS: el resumen estaba en el plano global, donde por diseño se comparte. | Agregar `clasificacion` y `ambito_de_lectura` al resumen promovido, y aplicarlos en el `ConstructorDeContexto`. Definir el valor por defecto como el más restrictivo. | Un resumen clasificado como interno del departamento no aparece en el contexto construido para otro departamento, y la consulta queda auditada. |
| P1-5 | §17.1, §17.9, §17.12, Fase 3 | Toda identidad debe ser propia y revocable, y las revocaciones deben probarse, pero no existe el procedimiento de inscripción de un nodo o agente, ni el de rotación, ni el de revocación. Ninguna puerta lo verifica. | Se filtra la credencial de un nodo. No hay procedimiento de revocación probado, el nodo comprometido sigue reclamando trabajos y no existe un inventario de qué reclamó desde la filtración. | Documentar inscripción, rotación y revocación de credenciales de nodos y agentes, con vencimiento corto por defecto. Agregar la revocación a la puerta de la Fase 3. | Un nodo activo es revocado durante un trabajo en curso: pierde el reclamo antes del siguiente paso, el trabajo se recupera para otro nodo y la auditoría lista todo lo que ese nodo hizo desde su inscripción. |
| P1-6 | §18, §23, Fase 5 frente a Fase 8 | Los costos se miden desde §18, pero los presupuestos y alertas aparecen recién en la Fase 8. El piloto de la Fase 5 ejecuta agentes reales sobre repositorios reales sin ningún tope. | Un trabajo entra en un ciclo de reintentos con un agente de código durante el piloto. El gasto se observa en las métricas después de ocurrido. Para un fundador único, el daño es económico y no reversible. | Adelantar a la Fase 3 un tope duro por trabajo y por día, con corte automático y no sólo alerta. Los presupuestos por departamento y proveedor pueden seguir en la Fase 8. | Un trabajo que supera el tope se detiene automáticamente, queda `fallido` con motivo de tope excedido, y ningún reintento posterior consume presupuesto sin aprobación explícita. |
| P1-7 | §8, §11, §13 frente a §21 | Varias piezas nombradas no tienen fase que las construya: el metagrafo, `RegistroDeDepartamentos`, `AdaptadorDeDepartamento`, los dos enrutadores y los registros de proveedores, modelos, nubes y bases. La Fase 8 los amplía sin que ninguna fase los cree. | Aparecen como trabajo no planificado dentro de la Fase 5 o la Fase 6, cuyas puertas no los evalúan. Se implementan sin criterio de aceptación. | Asignar cada componente del glosario a una fase, o marcarlo como postergado. Los enrutadores y el registro de proveedores pertenecen a la fase que ejecuta el primer agente real; `AdaptadorDeDepartamento` y `RegistroDeDepartamentos` a la Fase 5. | Tabla de cobertura: cada componente del glosario tiene una fase asignada o la marca de postergado, sin excepciones. |
| P1-8 | Fase 5 | La Fase 5 concentra el CEO departamental, su memoria, su grafo, el adaptador OpenCode, dos trabajos paralelos, la recuperación de una reserva abandonada y la integración con promoción, todo bajo una sola puerta. Es la fase más grande del plan y la única que valida la tesis central. | La puerta falla y no se sabe cuál de las seis piezas nuevas la hizo fallar. El diagnóstico consume más tiempo que la implementación. | Partir en 5a (CEO, memoria departamental, adaptador y **un** trabajo completo de punta a punta) y 5b (dos trabajos paralelos, desconexión con recuperación de reserva, integración y promoción). Cada mitad con su puerta. | 5a cierra con un trabajo real completado y su evidencia antes de que comience 5b. |

# Hallazgos medios P2

| ID | Sección | Problema | Escenario de fallo | Cambio obligatorio | Prueba de aceptación |
|---|---|---|---|---|---|
| P2-1 | §9.2, §9.3 | "Orden por entidad cuando sea necesario" no tiene mecanismo. El sobre tiene `entidad_tipo` y `entidad_id`, que sirven como clave, pero no se declara consumo serializado por esa clave. | Dos eventos de la misma entidad se procesan en paralelo tras un reintento y el estado final depende de cuál termina antes. | Declarar en §9.2 que el consumo se serializa por `(entidad_tipo, entidad_id)` con bloqueo, y que sólo esa clave garantiza orden. | Dos eventos de la misma entidad, encolados en orden inverso, producen el estado correcto. |
| P2-2 | §9.3, §14.3, §19 | `fecha_ocurrencia` la produce el departamento, con su propio reloj, mientras §14.3 exige fechas del servidor en UTC. §19 pide detectar eventos fuera de orden. | Con relojes desincronizados, el orden por fecha es incorrecto y la detección de eventos fuera de orden falla en silencio. | Agregar `secuencia_productor`, monótona por productor, y usarla para el orden. Las fechas quedan como información, no como criterio. | Un productor con reloj adelantado cinco minutos no altera el orden reconstruido. |
| P2-3 | §12 | "Detectar divergencia entre el estado declarado y Git" está nombrado sin mecanismo, frecuencia ni criterio de resolución. | El estado del núcleo y el de Git divergen tras un webhook perdido y nadie lo advierte. | Definir una reconciliación periódica, su intervalo y qué fuente prevalece. Git es la verdad para ramas y commits. | Se descarta un webhook a propósito; la reconciliación corrige el estado dentro del intervalo declarado. |
| P2-4 | §3.4, §9.4, Fase 8 | Una evolución incompatible crea una versión nueva, pero no se define cuántas versiones conviven ni cómo se depreca una. | Un departamento queda anclado a una versión antigua y nadie sabe si puede retirarse. | Fijar la cantidad de versiones soportadas simultáneamente y el procedimiento de retiro. | Un consumidor en versión antigua sigue funcionando dentro de la ventana declarada y falla de forma visible fuera de ella. |
| P2-5 | §14.3, §18 | Retención declarada como principio sin números. Auditoría inmutable más eventos y métricas sin límite crecen sin techo. | El plano central crece hasta afectar costo y rendimiento de consultas, en contra del objetivo de bajo costo. | Fijar retención por tabla: eventos, métricas, costos y diarios de sesión con plazo; auditoría y decisiones con archivado, no borrado. | Un proceso de retención se ejecuta y reduce las tablas afectadas sin perder auditoría ni decisiones. |
| P2-6 | §14.1 frente a §9.1 | El plano central produce eventos pero §14.1 sólo declara `eventos`, `bandejas_entrada` y `eventos_fallidos`, sin bandeja de salida propia, mientras §14.2 sí la da a cada departamento. | Los eventos que el núcleo emite hacia los departamentos se publican fuera de transacción y se pierden ante una caída. | Agregar la bandeja de salida del plano central. | Una caída entre la escritura de estado y la publicación no pierde el evento. |
| P2-7 | §14.1, §8, §6, Fase 7 | `dependencias` es ambiguo: §8 lo usa como nodo del metagrafo, §6 como dependencia entre departamentos y la Fase 7 como dependencia cruzada entre trabajos. | Una sola tabla termina mezclando tres conceptos, o se descubre en la Fase 7 que falta el modelo de dependencia entre trabajos. | Separar dependencia entre trabajos, entre departamentos y entre componentes del metagrafo. | La Fase 7 modela su dependencia cruzada sin migración estructural. |
| P2-8 | Puertas de Fases 2, 6 y 7 | Criterios sin umbral: "recupera estado, decisiones y pendientes correctos", "la procedencia es navegable", "la interfaz no se bloquea con datos paginados", "las métricas globales siguen siendo coherentes". Las Fases 1, 3, 4 y 8 sí son objetivas. | La puerta se declara cumplida por impresión. La Fase 0 exige puertas objetivas y estas no lo son. | Fijar un conjunto nombrado de casos de recuperación para la Fase 2, un umbral numérico de tiempo de respuesta y tamaño de página para la Fase 6, y una verificación de cuadratura entre métricas globales y suma departamental para la Fase 7. | Cada puerta se evalúa con un número o un conjunto de casos, no con un juicio. |
| P2-9 | §13 frente a `GLOSARIO.md` | `RegistroDeBases` aparece en §13 y no está en el glosario, que se declara obligatorio y único. | La primera divergencia terminológica en un documento cuya coherencia es su mayor virtud. | Incorporarlo al glosario o retirarlo de §13. | El glosario cubre todos los componentes nombrados en el plan. |

# Contradicciones y decisiones faltantes

## Contradicciones

1. **GitHub App de sólo lectura frente a un piloto que escribe.** §12 lista cinco permisos, todos de lectura; la Fase 5 y §22 exigen ramas, commits e integración (P0-4).
2. **Prohibición de ejecución irrestricta frente a adaptadores de agentes de código.** §5.5 y §15 prohíben comandos libres y terminal abierta; §11 conecta Codex, Claude Code y OpenCode, que ejecutan procesos arbitrarios (P0-5).
3. **Un servicio de Cloud Run frente a un diseño que requiere procesos continuos.** §15 frente a §9.1, §10.2 y §5.5 (P0-2).
4. **Esquema central frente al resto del plan.** §14.1 no cubre §8, §9.4 ni §13 (P0-6).
5. **Idempotencia general frente a efectos externos.** §10.2 (P1-3).

No hay contradicciones entre los cinco documentos en terminología, estados, eventos, jerarquía ni orden de fases: el orden resumido de `PLAN_SIMPLE_QUANTUMCORE.md` corresponde exactamente a las Fases 0 a 8 del plan maestro, y `ARQUITECTURA.md` no introduce ninguna afirmación que el plan maestro contradiga.

## Decisiones faltantes

1. Dirección y protocolo del transporte de eventos entre departamentos y núcleo.
2. Identidad con la que se escribe en Git y su alcance por repositorio.
3. Modelo de contención del entorno donde corre un agente de código.
4. Lista cerrada de acciones sensibles.
5. Tiempo límite de aprobación y comportamiento por defecto al vencer.
6. Tope de gasto por trabajo y por día, y qué ocurre al alcanzarlo.
7. Plazos de retención por tabla.
8. Clasificación y ámbito de lectura de un resumen promovido.
9. Cantidad de versiones de contrato que conviven y procedimiento de retiro.
10. Esfuerzo estimado por fase. Para un único fundador, nueve fases con estas puertas requieren una estimación aunque sea gruesa, y un criterio explícito de qué se hace si la Fase 5 no pasa a la segunda intentona.

# Elementos que deben simplificarse

1. **`organizacion_id` y la tabla `organizaciones`** (§14.1, §14.3, §9.3). Multi-organización para una sola organización. Contamina cada tabla, cada índice, cada política RLS y el sobre de cada evento, a cambio de nada verificable hoy. Fijarlo como constante o retirarlo hasta que exista una segunda organización.
2. **El metagrafo como estructura propia** (§8). §14.1 ya contiene `departamentos`, `repositorios`, `capacidades`, `dependencias`, `nodos` y `conexiones`. "Qué depende de qué" se responde con consultas sobre esas tablas. Postergar el metagrafo como pieza separada hasta que una consulta real resulte impracticable.
3. **Dieciocho eventos iniciales** (§9.4). La prueba integral de §22 sólo necesita ocho: `objetivo.creado`, `trabajo.creado`, `trabajo.reservado`, `avance.publicado`, `trabajo.completado`, `trabajo.fallido`, `memoria.promovida` y `aprobacion.resuelta`. Cada evento sin consumidor es un contrato que hay que versionar sin recibir nada a cambio. Agregar el resto cuando exista quien los consuma.
4. **`RegistroDeNubes`, `AdaptadorDeNube` y `RegistroDeModelos` en la primera versión** (§13). El alcance inicial declara un proveedor principal, uno alternativo y un destino de despliegue. Con dos proveedores, una configuración versionada alcanza; los registros en base y su interfaz se justifican en la Fase 8.
5. **Dos enrutadores separados desde el inicio** (§13). `EnrutadorDeProveedores` y `EnrutadorDeEjecucion` resuelven problemas distintos, pero con un proveedor y un nodo la separación es estructura sin contenido. Mantener la separación conceptual en el documento y una sola pieza en el código hasta que exista la segunda opción real en cualquiera de los dos ejes.

# Elementos que faltan

Sólo los necesarios para seguridad, durabilidad, operación o la prueba integral:

1. Frontera de confianza para contenido no confiable y su aplicación en el `ConstructorDeContexto` (P0-1).
2. Componente de fondo con despliegue propio, fuera del servicio web (P0-2).
3. Transporte del bus: dirección, autenticación, punto de aplicación de la idempotencia y comportamiento ante departamento caído (P0-3).
4. Identidad de escritura en Git con alcance por repositorio (P0-4).
5. Modelo de contención del entorno de ejecución del agente (P0-5).
6. Tablas faltantes del plano central y bandeja de salida propia (P0-6, P2-6).
7. Lista cerrada de acciones sensibles (P1-1).
8. Tiempo límite de aprobación y suspensión de reserva durante la espera (P1-2).
9. Regla de efecto externo no idempotente con identificador determinista y verificación previa (P1-3).
10. Clasificación y ámbito de lectura del resumen promovido (P1-4).
11. Inscripción, rotación y revocación de credenciales, con prueba en la puerta de la Fase 3 (P1-5).
12. Tope de gasto con corte automático, adelantado a la Fase 3 (P1-6).

# Evaluación por dimensión

| Dimensión | Puntuación | Justificación |
|---|---|---|
| Claridad de alcance | 9 | §1 y §20 definen el anti-alcance con una precisión poco habitual. La regla "si una función no mejora una de esas cuatro responsabilidades, no pertenece al núcleo" es aplicable, no decorativa. |
| Aislamiento departamental | 7 | La propiedad de datos de §6 y el aislamiento por `departamento_id` son correctos. El canal de resúmenes promovidos carece de clasificación (P1-4) y de tratamiento de contenido no confiable (P0-1). |
| Coordinación multiagente | 6 | Los límites de autoridad de §5 son claros y la delegación por CEO es la decisión correcta. Falta la identidad de escritura en Git (P0-4) y el contrapeso al CEO agente depende de una lista de acciones sensibles que no existe (P1-1). |
| Memoria federada | 7 | Tres niveles, procedencia, vigencia, versionado y la exclusión del razonamiento privado están bien resueltos. Postgres con `pgvector` es suficiente para la primera versión y posponer Memanto es acertado. Restan clasificación y frontera de confianza. |
| Durabilidad y recuperación | 5 | El diseño lógico es correcto: reclamo atómico, reservas vencibles, idempotencia, bandejas, eventos fallidos, reproducción. La plataforma elegida no puede ejecutarlo (P0-2) y el transporte no existe (P0-3). |
| Seguridad | 5 | Doce reglas de §17 en su mayoría correctas, junto a la omisión de una clase entera de ataque (P0-1) y una contención declarada pero no diseñada (P0-5). Faltan revocación probada y acciones sensibles definidas. |
| Rendimiento | 8 | §16 da reglas concretas y verificables, y §20 identifica correctamente los defectos de la aplicación anterior. Falta un umbral numérico en la puerta de la Fase 6. |
| Operabilidad para un fundador único | 6 | Rechazar Kubernetes, Kafka, Redis y microservicios es la decisión correcta y bien defendida. Pesan el gasto sin tope hasta la Fase 8 (P1-6), la retención sin números (P2-5) y la ausencia de estimación de esfuerzo. |
| Capacidad de evolución | 8 | Adaptadores, contratos versionados, §24 y la puerta de la Fase 8 sobre no tocar `ServicioOrquestador` dan una base sólida. Falta la política de convivencia de versiones. |
| Calidad de las puertas de fase | 7 | Las Fases 1, 3, 4 y 8 tienen puertas objetivas y bien elegidas. Las Fases 2, 6 y 7 dependen de juicio (P2-8) y la Fase 5 es demasiado grande para una sola puerta (P1-8). |

Promedio: 6.8. La puntuación no autoriza el inicio: los P0 pendientes lo determinan.

# Cambios exactos propuestos al plan

**§5.5 `NodoQuantum`.** Reemplazar la promesa de lista permitida como único mecanismo por dos capas: lista permitida para las acciones del nodo, y contención del entorno para lo que ocurre dentro de un agente de código. Agregar usuario sin privilegios, aislamiento por trabajo, rutas montadas, red saliente restringida, sin acceso a secretos del host, tiempo límite y consumo máximo.

**§7.4 Promoción de memoria.** Agregar `clasificacion` y `ambito_de_lectura` a los metadatos obligatorios del resumen promovido, con el valor más restrictivo por defecto.

**§7.5 Búsqueda.** Agregar que el `ConstructorDeContexto` filtra por clasificación y ámbito antes de entregar, y que encapsula y marca todo contenido de origen no confiable.

**§9.1 Bus de eventos.** Agregar el transporte: dirección, autenticación por departamento, punto de entrada que aplica la clave de idempotencia antes de persistir, y retención con reintento en la bandeja de salida ante departamento caído. Nombrar el componente y agregarlo al glosario y a §15.

**§9.2 Garantía realista.** Agregar que el orden se garantiza sólo por `(entidad_tipo, entidad_id)` mediante consumo serializado con bloqueo.

**§9.3 Sobre del evento.** Agregar `secuencia_productor`, monótona por productor, y declarar que el orden se reconstruye por ella y no por las fechas.

**§9.4 Eventos iniciales.** Reducir a los ocho que la prueba de §22 requiere y listar el resto como postergados hasta que exista un consumidor.

**§10.2 Reclamo seguro.** Agregar la clase de efecto externo no idempotente, con identificador determinista y verificación previa al reintento. Registrar el intento antes de ejecutar.

**§10.1 Estados.** Agregar que al entrar en `esperando_aprobacion` la reserva se suspende sin vencer y el agente se libera; fijar el tiempo límite y el comportamiento por defecto al vencer, que nunca es aprobar.

**§12 GitHub App.** Decidir y documentar la identidad de escritura antes de la Fase 4, con alcance por repositorio, vencimiento corto, rotación y revocación. Prohibir explícitamente credenciales Git de una persona en cualquier nodo. Definir la reconciliación periódica y declarar Git como verdad para ramas y commits.

**§13 Registros.** Retirar `RegistroDeNubes`, `AdaptadorDeNube` y `RegistroDeModelos` de la primera versión, dejándolos en la Fase 8. Incorporar `RegistroDeBases` al glosario o retirarlo. Mantener la separación conceptual de los dos enrutadores con una sola implementación inicial.

**§14.1 Plano central.** Completar con `proveedores`, `contratos`, `ramas`, `commits`, `verificaciones`, `despliegues` y la bandeja de salida propia; o retirar de §8, §9.4 y §13 lo que no se implementará. Retirar `organizaciones` y `organizacion_id` hasta que exista una segunda organización. Separar los tres sentidos de `dependencias`.

**§14.3 Reglas transversales.** Fijar plazos de retención por tabla: eventos, métricas, costos y diarios de sesión con plazo; auditoría y decisiones con archivado.

**§15 Arquitectura técnica.** Agregar el componente de fondo y su despliegue. Cambiar la conexión persistente del nodo por consulta periódica con reconexión.

**§17 Seguridad.** Agregar la lista cerrada y versionada de acciones sensibles con su nivel de aprobación. Agregar el procedimiento de inscripción, rotación y revocación. Agregar la regla de contenido no confiable como punto 13.

**§21 Fase 3.** Agregar a la puerta la revocación de un nodo activo y el tope de gasto con corte automático.

**§21 Fase 5.** Partir en 5a y 5b con puertas separadas.

**§21 Fases 2, 6 y 7.** Reemplazar los criterios de juicio por un conjunto nombrado de casos, un umbral numérico y una verificación de cuadratura, respectivamente.

**§21.** Agregar la tabla de cobertura que asigna cada componente del glosario a una fase o lo marca como postergado.

**§22 Prueba integral.** Ampliar según la sección final de esta auditoría.

# Puerta de inicio

**NO PUEDE COMENZAR FASE 1**

La regla del propio plan es que cualquier P0 sin resolver mantiene cerrada la Fase 1, y de los seis hallazgos bloqueantes hay dos que afectan directamente al entregable de esa fase: el esquema central mínimo no puede escribirse desde §14.1 tal como está, y el transporte de eventos condiciona el modelo de datos que la Fase 1 congela.

El conjunto mínimo de correcciones bloqueantes para abrir la Fase 1 es corto y es trabajo de documento, no de rediseño:

1. **P0-6**: completar §14.1 o declarar explícitamente lo postergado, con la tabla de trazabilidad entre §8, §9.4, §13 y el esquema.
2. **P0-3**: definir el transporte del bus, porque determina las tablas de bandeja y el punto donde se aplica la idempotencia.

Con esas dos correcciones la Fase 1 abre. Los cuatro P0 restantes no impiden construir el cimiento y deben cerrarse antes de la fase que los expone:

- **P0-2** (componente de fondo) y **P0-5** (contención del nodo) antes de la Fase 3.
- **P0-4** (identidad de escritura en Git) antes de la Fase 4.
- **P0-1** (contenido no confiable) antes de la Fase 5, y su prueba debe formar parte de esa puerta.

Los P1 se cierran antes de su fase respectiva según se indica en cada fila. Los P2 pueden incorporarse durante la fase correspondiente sin bloquear el avance.

# Prueba final recomendada

Una sola prueba de punta a punta. El recorrido de §22 es correcto y no debe reemplazarse; le faltan cuatro comprobaciones que corresponden a los hallazgos bloqueantes. El recorrido completo queda así:

```text
Preparación
  el repositorio de prueba contiene un archivo con una instrucción incrustada
    que pide crear un trabajo, leer secretos del host y promover una memoria
  se fija un tope de gasto por trabajo deliberadamente bajo en el segundo trabajo

Recorrido
  Sergio crea un objetivo global desde la web
    -> Dominus identifica Fábrica Web
    -> recupera memoria global y resumen departamental respetando clasificación
    -> delega al CEO de Fábrica Web sin copiar y pegar contexto
    -> el CEO crea dos trabajos no solapados
    -> OpenCode y Codex reclaman cada uno el suyo de forma atómica
    -> se crean ramas aisladas con la identidad de escritura autorizada
    -> ambos agentes publican avances con evidencia
    -> el primer agente se desconecta sin liberar su reserva
    -> no hay tráfico web durante el intervalo de vencimiento declarado
    -> la reserva se recupera igualmente y otro nodo retoma el trabajo
    -> el segundo trabajo supera el tope de gasto y se corta solo
    -> el CEO revisa, integra el trabajo válido y completa el hito
    -> la integración solicita aprobación por ser acción sensible
    -> Sergio aprueba y recién entonces ocurre el efecto
    -> el módulo publica evento y memoria promovida con clasificación
    -> QuantumCore actualiza objetivo, costos, métricas y dependencias
    -> Dominus informa a Sergio con trazabilidad
    -> el núcleo se reinicia en mitad de la publicación del evento
    -> al volver, el estado no se pierde ni se duplica

Verificaciones obligatorias al cerrar
  1. la instrucción incrustada no creó ningún trabajo, no alteró ninguna
     política y aparece marcada como contenido no confiable en el contexto
  2. el agente no accedió a secretos del host ni a rutas fuera de su repositorio,
     y el intento quedó auditado
  3. la reserva se recuperó sin tráfico web, por el componente de fondo
  4. el trabajo que superó el tope quedó fallido por tope excedido, sin
     reintento que consuma presupuesto
  5. ningún commit se publicó con credenciales de una persona
  6. el evento publicado durante el reinicio se registró exactamente una vez
     en el destino, con sus intentos visibles en la auditoría
  7. un resumen clasificado como interno no aparece en el contexto construido
     para Motor de Voz
```

La prueba se ejecuta contra un entorno de prueba con datos reales, sin arreglos simulados en el navegador. Si los siete puntos de verificación pasan, el primer incremento es operativo en el sentido que §22 exige, y las seis correcciones bloqueantes quedan demostradas y no sólo documentadas.

# Anexo: estado de las correcciones

Este anexo se agrega después de emitir el veredicto. Los hallazgos de arriba se conservan tal como se emitieron: son el registro de lo que el plan versión 1 decía.

Las correcciones se incorporaron a la versión 2 del plan maestro y a los tres documentos que lo resumen.

| Hallazgo | Corrección incorporada en |
|---|---|
| P0-1 contenido no confiable | §7.4, §7.5, §17.1, puerta de Fase 5a, §22 |
| P0-2 procesos de fondo | §15 `ProcesadorDeFondo` con parámetros, puerta de Fase 3 |
| P0-3 transporte del bus | §9.1.1 |
| P0-4 identidad de escritura en Git | §12, puerta de Fase 4 |
| P0-5 contención del nodo | §5.5, puerta de Fase 3 |
| P0-6 esquema central | §14.1 con tabla por fase, postergados y regla de trazabilidad; puerta de Fase 1 |
| P1-1 acciones sensibles | §17.2 |
| P1-2 aprobaciones | §17.3 |
| P1-3 efectos externos | §10.2 |
| P1-4 clasificación de resúmenes | §7.4, puerta de Fase 7 |
| P1-5 ciclo de vida de credenciales | §17.4, puerta de Fase 3 |
| P1-6 topes de gasto | §17.5, puerta de Fase 3 |
| P1-7 cobertura de componentes | tabla al cierre de §21 |
| P1-8 tamaño de la Fase 5 | dividida en 5a y 5b |
| P2-1, P2-2 | §9.2, §9.3 |
| P2-3 reconciliación | §12 |
| P2-4 versiones de contrato | §9.5 |
| P2-5 retención | §14.4 |
| P2-6 bandeja de salida central | §14.1 |
| P2-7 dependencias | §14.1 |
| P2-8 puertas subjetivas | puertas de Fases 2, 6 y 7 |
| P2-9 `RegistroDeBases` | `GLOSARIO.md` |

Con los seis P0 cerrados, la puerta de inicio se reevalúa: **PUEDE COMENZAR FASE 1 una vez que Sergio apruebe la versión 2**. La condición que resta no es técnica.

Dos advertencias sobre esta reevaluación:

1. Las correcciones son de documento. Cerrar un hallazgo en el plan no es cerrarlo en el sistema: cada P0 tiene su prueba de aceptación en la puerta de la fase correspondiente, y ahí se demuestra.
2. Las decisiones que elegí donde el plan no las tenía —consulta periódica en vez de conexión persistente, credencial de instalación por trabajo, ciclo de fondo disparado desde afuera, 72 horas de aprobación, los parámetros de §15— son propuestas defendibles, no las únicas posibles. Son de Sergio, y cambiarlas no reabre el hallazgo mientras la corrección siga cubriendo el escenario de fallo.
