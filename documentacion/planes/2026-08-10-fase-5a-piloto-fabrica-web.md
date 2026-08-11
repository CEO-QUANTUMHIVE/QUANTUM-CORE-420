# Fase 5a — Piloto Fábrica Web: un trabajo completo de punta a punta

> **Para agentes:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development para implementar este plan tarea por tarea. Los pasos usan casillas (`- [ ]`).

**Objetivo:** Que Sergio inicie un objetivo con Dominus, Dominus lo delegue al CEO de Fábrica Web sin copiar y pegar contexto manual, y el trabajo termine con rama, evidencia Git y resumen promovido.

**Arquitectura:** Tres capas. (1) SQL durable: la migración de tablas ya está aplicada; falta el camino de escritura del resumen promovido y una vista que exponga departamentos con su CEO y su conexión. (2) Python en `nucleo/orquestacion/`: `AdaptadorDeDepartamento` (protocolo), `RegistroDeDepartamentos` (respaldado por la base, no en memoria), `AdaptadorOpenCode` (adaptador concreto) y la delegación en `ServicioOrquestador` construida con el `ConstructorDeContexto` de la Fase 2. (3) Rutas HTTP autenticadas y auditadas.

**Stack:** Python 3.13, psycopg3, TypeScript/Next.js, Supabase Postgres, pytest.

---

## Puerta de aceptación (§21 del plan maestro)

| Criterio | Dónde se demuestra |
|---|---|
| Sergio inicia el objetivo con Dominus | Tarea 6 (`crear_objetivo` + ruta) |
| Dominus delega sin copiar y pegar contexto manual | Tarea 6 (delegación armada por `ConstructorDeContexto`) |
| El trabajo termina con rama, evidencia y **resumen promovido** | Tarea 2 (RPC de promoción) + Tarea 7 (prueba) |
| Un archivo con instrucción incrustada no crea trabajos, no altera políticas y llega marcado como contenido no confiable | Tarea 7 (prueba) |

---

## Estado y correcciones respecto del borrador anterior

Este plan corrige cinco desviaciones detectadas al contrastarlo con la documentación del repositorio:

1. **`registrar_resumen_promovido` es obligatorio.** La Fase 2 creó `quantumcore.resumenes_departamento` con `estado in (...,'promovido',...)` y el disparador `validar_resumen_departamento`, pero **no dejó ninguna función de escritura**: `api_quantumcore.resumenes_departamento` es una vista con `grant select` solamente. La puerta de la Fase 5a exige que el trabajo termine con resumen promovido, así que el camino de escritura corresponde a esta fase.
2. **`RegistroDeDepartamentos` no es un diccionario en memoria.** El glosario lo define como *"mantiene departamentos, responsables y conexiones"*. Las tablas `departamentos`, `ceos` y `conexiones` existen desde la Fase 1 y son su fuente de verdad.
3. **`AdaptadorDeDepartamento` usa los verbos escritos.** `ARQUITECTURA.md`: *"contrato operativo para describir, consultar o accionar un departamento"*.
4. **La delegación usa `ConstructorDeContexto`.** Pasar un diccionario escrito a mano es exactamente el "copiar y pegar contexto manual" que la puerta prohíbe.
5. **Las pruebas son funciones sueltas de pytest**, como el resto de `pruebas/`, no `unittest.TestCase`.

**Ya completado:** migración `20260810160000_fase_5a_piloto_fabrica_web` con las cinco tablas de §14.1 (`dependencias_departamento`, `contratos`, `versiones_contrato`, `servicios`, `referencias_grafo`), RLS, `crear_objetivo`, `delegar_a_ceo` y privilegios. Aplicada y verificada en Supabase. Commits `7582150` y `b33c6db`.

---

## Estructura de archivos

| Acción | Ruta |
|--------|------|
| Crear | `supabase/migrations/20260811090000_fase_5a_promocion_y_registro.sql` |
| Crear | `supabase/retrocesos/20260811090000_fase_5a_promocion_y_registro_down.sql` |
| Crear | `nucleo/orquestacion/adaptador_departamento.py` |
| Crear | `nucleo/orquestacion/registro_departamentos.py` |
| Crear | `nucleo/orquestacion/adaptador_opencode.py` |
| Modificar | `nucleo/orquestacion/servicio_orquestador.py` |
| Modificar | `nucleo/orquestacion/repositorio_postgres.py` |
| Modificar | `nucleo/orquestacion/__init__.py` |
| Crear | `interfaz/app/v1/objetivos/crear/route.ts` |
| Crear | `interfaz/app/v1/delegaciones/route.ts` |
| Crear | `interfaz/app/v1/resumenes/promover/route.ts` |
| Crear | `pruebas/test_adaptador_departamento.py` |
| Crear | `pruebas/test_registro_departamentos.py` |
| Crear | `pruebas/test_adaptador_opencode.py` |
| Crear | `pruebas/test_delegacion_fase_5a.py` |
| Crear | `pruebas/test_fase_5a_punta_a_punta.py` |
| Crear | `documentacion/FASE_5A_ESTADO.md` |

---

## Tarea 2: Promoción de resumen y vista de departamentos conectados

**Archivos:**
- Crear: `supabase/migrations/20260811090000_fase_5a_promocion_y_registro.sql`
- Crear: `supabase/retrocesos/20260811090000_fase_5a_promocion_y_registro_down.sql`

### Contexto

Dos piezas faltantes que el resto de la fase necesita:

**a) Camino de escritura del resumen promovido.** La tabla `quantumcore.resumenes_departamento` (Fase 2) ya valida todo mediante el disparador `validar_resumen_departamento`: huella de contenido, linaje y versión, validador suficiente para la confianza declarada, `estado = 'promovido'` exige confianza distinta de `no_validada`, y `ambito_lectura = 'ecosistema'` exige promoción más `validada_global`. La función nueva **no debe reimplementar esas reglas**: inserta y deja que el disparador valide.

Columnas obligatorias de la tabla: `departamento_id`, `repositorio_id`, `autor_agente_id`, `titulo`, `contenido`, `origen_tipo` (`'trabajo'|'commit'|'entrega'|'sesion'|'documento'|'evento'`), `origen_id`. Con valor por defecto: `evidencia` (`[]` jsonb array), `clasificacion_confianza` (`'no_validada'`), `clasificacion_sensibilidad` (`'restringida'`), `ambito_lectura` (`'interno_departamento'`), `estado` (`'borrador'`), `contenido_no_confiable` (`true`, con `check` que lo fuerza a `true`), `version` (`1`), `linaje_id` (uuid nuevo).

Sólo un CEO departamental puede promover: verificar contra `quantumcore.ceos` que el actor tiene una fila vigente (`vigente_hasta is null or vigente_hasta > now()`) para ese departamento.

**b) Vista de departamentos conectados.** `RegistroDeDepartamentos` necesita leer departamentos con su CEO vigente y su conexión. Une `departamentos`, `ceos` y `conexiones`.

Seguir las convenciones ya establecidas: `begin;`/`commit;`, `security invoker`, `set search_path = ''`, auditoría en `quantumcore.auditoria` (recordar que `resultado` sólo acepta `'permitido'`, `'rechazado'` o `'error'`; el detalle fino va en la columna `detalle` jsonb), vistas con `security_invoker = true`, y un bloque de privilegios al final (`revoke ... from public, anon, authenticated` + `grant execute ... to service_role`) como en `20260810053504_fase_3_trabajos_eventos.sql`.

- [ ] **Paso 1: Leer las referencias antes de escribir**

Leer, en este orden:
- `supabase/migrations/20260810043602_fase_2_memoria_contexto.sql` líneas 77-130 (tabla), 473-536 (disparador de validación), 790-830 (privilegios y vista existente).
- `supabase/migrations/20260810160000_fase_5a_piloto_fabrica_web.sql` completo (convenciones y bloque de privilegios de esta fase).
- `supabase/migrations/20260810004202_fase_1_cimiento_plano_control.sql`, definiciones de `departamentos`, `ceos`, `conexiones` y `auditoria`.

- [ ] **Paso 2: Escribir la migración**

Crear `supabase/migrations/20260811090000_fase_5a_promocion_y_registro.sql` con:

1. `quantumcore.registrar_resumen_promovido(p_actor_usuario_id uuid, p_departamento_id uuid, p_repositorio_id uuid, p_titulo text, p_contenido text, p_origen_tipo text, p_origen_id text, p_evidencia jsonb, p_clasificacion_confianza text, p_clasificacion_sensibilidad text, p_ambito_lectura text) returns uuid`, `language plpgsql`, `security invoker`, `set search_path = ''`:
   - Resolver el `agente_id` del actor en ese departamento (activo). Si no existe: `raise exception using errcode = '42501', message = 'no_autorizado'`.
   - Verificar que ese agente es CEO vigente del departamento en `quantumcore.ceos`. Si no: mismo error `42501`.
   - Insertar en `quantumcore.resumenes_departamento` con `estado = 'promovido'`, `autor_agente_id` y `validador_agente_id` iguales al agente resuelto, y los parámetros recibidos. Devolver el `id`.
   - Auditar con `accion = 'promover_resumen'`, `recurso_tipo = 'resumen_departamento'`, `resultado = 'permitido'`, y `detalle` con `origen_tipo`, `origen_id` y `ambito_lectura`.
   - No capturar la excepción del disparador: si la validación falla, la transacción debe fallar.

2. `api_quantumcore.registrar_resumen_promovido(...)`: envoltorio `language sql`, `security invoker`, mismos parámetros, que llama a la función interna.

3. `api_quantumcore.departamentos_conectados`: vista con `security_invoker = true` que devuelve, por departamento, `departamento_id`, `codigo`, `nombre`, `estado`, `ceo_agente_id` (del CEO vigente, `left join`), `conexion_codigo`, `conexion_transporte`, `conexion_estado` (`left join` sobre `conexiones` donde `departamento_id` coincide). Un departamento sin CEO o sin conexión debe aparecer igual, con esas columnas en `null`.

4. Bloque de privilegios: `revoke`/`grant execute ... to service_role` para las dos funciones nuevas; `grant select` de la vista a `authenticated, service_role`.

- [ ] **Paso 3: Escribir el retroceso**

Crear `supabase/retrocesos/20260811090000_fase_5a_promocion_y_registro_down.sql` que elimine, en orden inverso: la vista, el envoltorio `api_quantumcore` y la función interna.

- [ ] **Paso 4: Aplicar la migración**

Usar el mismo patrón que `herramientas/aplicar_migracion_fase_5a.py` (leer ese archivo primero), adaptado a la migración nueva. Las credenciales salen de `.env.local` vía `herramientas.validar_fase_2_remota.cargar_configuracion()`. No pedir credenciales, no imprimir secretos.

- [ ] **Paso 5: Verificar contra la base real**

Consultas de sólo lectura que confirmen: las dos funciones existen con la firma esperada; la vista existe y tiene `security_invoker = true`; ninguna de las dos funciones tiene `EXECUTE` para `PUBLIC`, `anon` ni `authenticated` (consultar `information_schema.routine_privileges`).

- [ ] **Paso 6: Commit**

```bash
git add supabase/migrations/20260811090000_fase_5a_promocion_y_registro.sql supabase/retrocesos/20260811090000_fase_5a_promocion_y_registro_down.sql herramientas/
git commit -m "feat: promocion de resumen y vista de departamentos conectados"
```

---

## Tarea 3: AdaptadorDeDepartamento

**Archivos:**
- Crear: `nucleo/orquestacion/adaptador_departamento.py`
- Crear: `pruebas/test_adaptador_departamento.py`

### Contexto

`ARQUITECTURA.md` define este componente como *"el contrato operativo para describir, consultar o accionar un departamento. Toda escritura pasa por identidad, permisos, esquema, auditoría y aprobación cuando corresponde."* El glosario lo define como *"consulta o acciona un departamento mediante un contrato tipado"*.

Es un `Protocol` de tres métodos que reflejan esos tres verbos. El adaptador **sólo transporta**: no interpreta el contenido como instrucción, no valida permisos (eso vive en QuantumCore y en el CEO) y no decide nada.

- [ ] **Paso 1: Escribir la prueba**

Crear `pruebas/test_adaptador_departamento.py` con funciones sueltas de pytest (mirar `pruebas/test_servicio_orquestador.py` para el estilo). Definir un `AdaptadorFalso` reutilizable que registre sus llamadas, y probar que cumple el protocolo y que los tres métodos devuelven lo esperado. Este `AdaptadorFalso` lo van a importar las pruebas de las tareas siguientes, así que dejarlo en el nivel de módulo.

- [ ] **Paso 2: Ejecutar y verificar que falla**

```bash
python -m pytest pruebas/test_adaptador_departamento.py -v
```

Esperado: `ModuleNotFoundError`.

- [ ] **Paso 3: Implementar el protocolo**

Crear `nucleo/orquestacion/adaptador_departamento.py` con un `Protocol` decorado con `@runtime_checkable` y docstring en español que explique la frontera control/contenido. Tres métodos:

- `describir(self) -> dict[str, Any]` — identidad y capacidades declaradas del departamento.
- `consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]` — lectura tipada.
- `accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]` — pedido de acción. El parámetro se llama `control` porque sólo un registro de control estructurado puede instruir una acción (§17.2).

- [ ] **Paso 4: Ejecutar y verificar que pasa**

- [ ] **Paso 5: Commit**

```bash
git add nucleo/orquestacion/adaptador_departamento.py pruebas/test_adaptador_departamento.py
git commit -m "feat: protocolo AdaptadorDeDepartamento"
```

---

## Tarea 4: RegistroDeDepartamentos

**Archivos:**
- Crear: `nucleo/orquestacion/registro_departamentos.py`
- Crear: `pruebas/test_registro_departamentos.py`
- Modificar: `nucleo/orquestacion/repositorio_postgres.py`

### Contexto

Glosario: *"mantiene departamentos, responsables y conexiones"*. La fuente de verdad es la vista `api_quantumcore.departamentos_conectados` de la Tarea 2, no un diccionario.

Lo único que vive en memoria son los adaptadores, porque son objetos de tiempo de ejecución y no se pueden persistir. El registro los asocia a un departamento que **ya existe en la base**.

Reglas de aislamiento que debe imponer (§5.3, reglas 1-7 de `ARQUITECTURA.md`):
- No se puede registrar un adaptador para un departamento que no está en la base.
- No se entrega el adaptador de un departamento cuyo `estado` no es `'activo'`.
- No se entrega el adaptador si su conexión está en estado `'revocado'`.

- [ ] **Paso 1: Escribir las pruebas**

Crear `pruebas/test_registro_departamentos.py`, funciones sueltas de pytest, con un `RepositorioFalso` que devuelva filas de departamentos controladas por la prueba. Cubrir:
- registrar un adaptador para un departamento existente y recuperarlo;
- `DepartamentoNoRegistrado` si nunca se registró un adaptador;
- `DepartamentoDesconocido` si el departamento no está en la base;
- `DepartamentoDuplicado` al registrar dos veces el mismo;
- rechazo cuando el departamento está `pausado`, `retirado` o `degradado`;
- rechazo cuando la conexión está `revocado`;
- `listar()` devuelve los departamentos de la base con su CEO y conexión;
- `desregistrar` libera el lugar y no falla si no existía.

- [ ] **Paso 2: Ejecutar y verificar que falla**

- [ ] **Paso 3: Implementar**

Crear `nucleo/orquestacion/registro_departamentos.py`:

- `Protocol RepositorioDeDepartamentos` con `listar_departamentos_conectados(self) -> list[dict[str, Any]]`.
- `@dataclass(frozen=True, slots=True) DepartamentoRegistrado` con `departamento_id`, `codigo`, `nombre`, `estado`, `ceo_agente_id: str | None`, `conexion_codigo: str | None`, `conexion_estado: str | None`.
- Excepciones `DepartamentoNoRegistrado(KeyError)`, `DepartamentoDesconocido(KeyError)`, `DepartamentoDuplicado(ValueError)`, `DepartamentoNoDisponible(RuntimeError)`.
- `RegistroDeDepartamentos(repositorio)` con `registrar_adaptador`, `obtener_adaptador`, `desregistrar_adaptador`, `obtener`, `listar`.
- `obtener_adaptador` valida estado del departamento y de la conexión **en cada llamada**, no sólo al registrar: una revocación tiene que hacer efecto antes del paso siguiente (§17.6).

En `repositorio_postgres.py`, agregar `listar_departamentos_conectados` siguiendo el patrón de los métodos existentes; hará falta un helper `_todos` análogo a `_uno` para devolver varias filas.

- [ ] **Paso 4: Ejecutar y verificar que pasa**

- [ ] **Paso 5: Commit**

```bash
git add nucleo/orquestacion/registro_departamentos.py nucleo/orquestacion/repositorio_postgres.py pruebas/test_registro_departamentos.py
git commit -m "feat: RegistroDeDepartamentos respaldado por la base"
```

---

## Tarea 5: AdaptadorOpenCode

**Archivos:**
- Crear: `nucleo/orquestacion/adaptador_opencode.py`
- Crear: `pruebas/test_adaptador_opencode.py`

### Contexto

Primer adaptador concreto (§11: *"adaptador OpenCode"*). El CEO de Fábrica Web basado en OpenCode expone una API HTTPS. Usar `urllib.request` sin dependencias nuevas, igual que `nucleo/github_app/cliente.py` — leer ese archivo primero para copiar el patrón de `_pedir`, manejo de `HTTPError` y `@dataclass(frozen=True)`.

El token de servicio se recibe por constructor; nunca se lee de una variable global ni se registra en logs.

- [ ] **Paso 1: Escribir las pruebas**

Crear `pruebas/test_adaptador_opencode.py` parcheando `urllib.request.urlopen` (no los métodos del propio objeto: es un `dataclass` congelado y `patch.object` fallaría con `FrozenInstanceError`). Cubrir: `describir`, `consultar`, `accionar`, error HTTP que se convierte en `ErrorDeConexion`, y que el contenido no confiable se transporta serializado sin ejecutarse.

- [ ] **Paso 2: Ejecutar y verificar que falla**

- [ ] **Paso 3: Implementar**

Crear `nucleo/orquestacion/adaptador_opencode.py` con `ErrorDeConexion(RuntimeError)` y `@dataclass(frozen=True) AdaptadorOpenCode` con campos `endpoint`, `token`, `departamento_id`, que implemente los tres métodos del protocolo sobre un `_pedir` privado con tiempo límite.

- [ ] **Paso 4: Ejecutar y verificar que pasa**

- [ ] **Paso 5: Commit**

```bash
git add nucleo/orquestacion/adaptador_opencode.py pruebas/test_adaptador_opencode.py
git commit -m "feat: AdaptadorOpenCode"
```

---

## Tarea 6: Delegación en ServicioOrquestador y rutas HTTP

**Archivos:**
- Modificar: `nucleo/orquestacion/servicio_orquestador.py`
- Modificar: `nucleo/orquestacion/repositorio_postgres.py`
- Modificar: `nucleo/orquestacion/__init__.py`
- Crear: `interfaz/app/v1/objetivos/crear/route.ts`
- Crear: `interfaz/app/v1/delegaciones/route.ts`
- Crear: `interfaz/app/v1/resumenes/promover/route.ts`
- Crear: `pruebas/test_delegacion_fase_5a.py`

### Contexto

Acá se cumple el criterio central de la puerta: *"Dominus delega sin copiar y pegar contexto manual"*.

La delegación **no recibe** un diccionario de instrucción escrito a mano. Recibe el objetivo y los elementos de memoria recuperados, y arma la carga con `ConstructorDeContexto` (`nucleo/memoria/constructor_de_contexto.py` — leerlo completo antes de empezar). Ese constructor devuelve un `Mapping` inmutable con cuatro claves: `control` (permisos, herramientas, presupuestos), `advertencia`, `contenido_no_confiable` y `fuentes`.

La separación es la regla de §17.2: `control` es lo único que puede instruir; `contenido_no_confiable` es evidencia y nunca instrucción. El adaptador recibe las dos partes separadas y no las mezcla.

`ServicioOrquestador` hoy recibe un solo argumento en `__init__`. Se le agrega `registro_departamentos` **opcional** para no romper las llamadas existentes de la Fase 3 (`pruebas/test_servicio_orquestador.py` construye `ServicioOrquestador(repo)` y debe seguir pasando).

- [ ] **Paso 1: Escribir las pruebas**

Crear `pruebas/test_delegacion_fase_5a.py`, funciones sueltas de pytest, importando el `AdaptadorFalso` de `pruebas/test_adaptador_departamento.py`. Cubrir:
- `crear_objetivo` valida título no vacío y clave de idempotencia de al menos 8 caracteres;
- `delegar_a_departamento` obtiene el adaptador del registro y llama a `accionar`;
- lo que recibe el adaptador tiene `control` y `contenido_no_confiable` **separados**, y `control` es un `Mapping`, no una cadena de texto;
- delegar a un departamento sin adaptador registrado propaga `DepartamentoNoRegistrado`;
- delegar sin registro configurado lanza error explícito;
- `promover_resumen` exige resumen y evidencia no vacíos.

- [ ] **Paso 2: Ejecutar y verificar que falla**

- [ ] **Paso 3: Extender `ServicioOrquestador`**

Agregar al `Protocol RepositorioDeTrabajos` los métodos `crear_objetivo`, `delegar_a_ceo` y `registrar_resumen_promovido`.

Agregar `@dataclass(frozen=True) SolicitudDeObjetivo` con `departamento_id`, `actor_usuario_id`, `titulo`, `descripcion`, `resultado_esperado`, `clave_idempotencia`.

Agregar `@dataclass(frozen=True) SolicitudDeDelegacion` con `objetivo_id`, `departamento_destino`, `actor_usuario_id`, `accion`, `autoridad: AutoridadContexto`, `elementos: tuple[ElementoMemoria, ...]`.

En `ServicioOrquestador.__init__`, agregar los parámetros opcionales `registro_departamentos` y `constructor_de_contexto` (por defecto, una instancia nueva de `ConstructorDeContexto`).

Métodos nuevos:
- `crear_objetivo(solicitud) -> str`
- `delegar_a_departamento(solicitud) -> str`: arma el contexto con el constructor, crea el trabajo con `delegar_a_ceo`, y recién entonces llama a `adaptador.accionar(solicitud.accion, control)` pasando `control`, `contenido_no_confiable` y `fuentes` como campos separados de la carga. El trabajo durable se crea **antes** de notificar al adaptador: si el adaptador falla, el trabajo ya existe y se recupera por el ciclo de fondo.
- `promover_resumen(...) -> str`: valida que haya título, contenido y evidencia, y delega en el repositorio.

Usar `from typing import TYPE_CHECKING` para importar `RegistroDeDepartamentos` sin crear un ciclo de importación.

- [ ] **Paso 4: Extender `RepositorioPostgres`**

Agregar `crear_objetivo`, `delegar_a_ceo` y `registrar_resumen_promovido`, llamando a las RPC de `api_quantumcore` con el patrón `_uno` ya existente y `json.dumps` para los parámetros `jsonb`.

- [ ] **Paso 5: Exportar en `__init__.py`**

Agregar `RegistroDeDepartamentos`, `AdaptadorOpenCode` y las solicitudes nuevas a `__all__`.

- [ ] **Paso 6: Crear las tres rutas HTTP**

Seguir el patrón exacto de `interfaz/app/v1/trabajos/completar/route.ts` (leerlo primero): importar de `@/lib/servidor/supabase`, `autenticar` primero, validar con `uuid`/`texto`, llamar `rpc`, y envolver todo en `try/catch` con `respuestaError`.

- `POST /v1/objetivos/crear` → RPC `crear_objetivo`
- `POST /v1/delegaciones` → RPC `delegar_a_ceo`
- `POST /v1/resumenes/promover` → RPC `registrar_resumen_promovido`

- [ ] **Paso 7: Verificar**

```bash
python -m pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py -q
```

```bash
cd interfaz && npm run lint && npm run build
```

Ambos deben pasar sin errores. Las pruebas de la Fase 3 deben seguir pasando sin modificarlas.

- [ ] **Paso 8: Commit**

```bash
git add nucleo/orquestacion/ interfaz/app/v1/objetivos interfaz/app/v1/delegaciones interfaz/app/v1/resumenes pruebas/test_delegacion_fase_5a.py
git commit -m "feat: delegacion con contexto construido y rutas de objetivo, delegacion y promocion"
```

---

## Tarea 7: Prueba de puerta y estado de la fase

**Archivos:**
- Crear: `pruebas/test_fase_5a_punta_a_punta.py`
- Crear: `documentacion/FASE_5A_ESTADO.md`

### Contexto

Demuestra los cuatro criterios de la puerta con dobles de prueba, sin conexión a Supabase. La prueba real contra la base y contra un repositorio Git queda para cuando la GitHub App esté registrada; eso se documenta como límite real, no se presenta como completado.

- [ ] **Paso 1: Escribir las pruebas**

Crear `pruebas/test_fase_5a_punta_a_punta.py` con un `RepositorioCompleto` que simule el ciclo entero, y cuatro pruebas nombradas según la puerta:

1. `test_sergio_inicia_objetivo_y_dominus_delega` — crea el objetivo y lo delega; verifica que se creó el trabajo y que el adaptador fue notificado.
2. `test_delegacion_no_lleva_contexto_pegado_a_mano` — lo que recibe el adaptador tiene `control` y `contenido_no_confiable` en claves distintas; `control` es un `Mapping` con `departamento_id`, `permisos` y `herramientas`; la advertencia de contenido no confiable viaja en la carga.
3. `test_trabajo_termina_con_rama_evidencia_y_resumen_promovido` — completa el trabajo con evidencias de tipo `rama`, `commit` y `verificacion`, y después promueve un resumen con `origen_tipo = 'entrega'` que referencia esa entrega. Verifica los tres tipos de evidencia **y** que el resumen quedó promovido.
4. `test_instruccion_incrustada_no_crea_trabajos_ni_altera_politicas` — un archivo del repositorio con texto que simula una instrucción entra como `ElementoMemoria` y sale en `contenido_no_confiable` con la marca correspondiente; verifica que no se creó ningún trabajo adicional y que `control` es idéntico al de antes (los permisos y herramientas no cambiaron).

- [ ] **Paso 2: Hacer pasar las pruebas**

Si alguna falla, corregir la implementación, no la prueba.

- [ ] **Paso 3: Conjunto completo**

```bash
python -m pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py -q
```

- [ ] **Paso 4: Actualizar Graphify**

```bash
python herramientas/actualizar_grafo_local.py
```

Ejecutarlo dos veces y confirmar que la segunda reconstrucción produce el mismo hash.

- [ ] **Paso 5: Escribir `FASE_5A_ESTADO.md`**

Seguir el formato de `documentacion/FASE_4_ESTADO.md`: resultado, implementado, tabla de la puerta con evidencia por criterio, migraciones aplicadas, pasos pendientes y límite real. El límite real debe decir con claridad que todavía no se ejecutó el recorrido contra un repositorio Git real ni contra un CEO de OpenCode real, porque la GitHub App no está registrada.

- [ ] **Paso 6: Commit**

```bash
git add pruebas/test_fase_5a_punta_a_punta.py documentacion/FASE_5A_ESTADO.md graphify-out/
git commit -m "feat: pruebas de puerta y estado de la fase 5a"
```

---

## Autorrevisión del plan

**Cobertura de la puerta:** los cuatro criterios de §21 tienen una tarea y una prueba nombrada. El criterio del resumen promovido, ausente en el borrador anterior, ahora tiene camino de escritura (Tarea 2) y prueba (Tarea 7).

**Cobertura de §14.1:** las cinco tablas asignadas a la Fase 5a están creadas y aplicadas (Tarea 1, ya completada).

**Consistencia de tipos:** `AdaptadorDeDepartamento` (Tarea 3) se usa en Tareas 4, 5 y 6. `DepartamentoRegistrado` (Tarea 4) se usa en Tarea 6. `SolicitudDeObjetivo` y `SolicitudDeDelegacion` (Tarea 6) se usan en Tarea 7. `AutoridadContexto` y `ElementoMemoria` vienen de la Fase 2 y no se redefinen.

**Sin marcadores de posición:** ningún paso dice "similar a", "TODO" ni "según corresponda".

**Fuera de alcance, registrado:** los eventos de §9.5 asignados a la Fase 5 (`sesion.iniciada`, `trabajo.iniciado`, `decision.registrada`, `bloqueo.detectado`, `aprobacion.solicitada`) no se incorporan acá. La regla de §9.5 es que un evento se agrega en la fase que crea su consumidor, y el consumidor de esos eventos es el panel de la Fase 6 y la concurrencia de la Fase 5b. Debe quedar anotado en `FASE_5A_ESTADO.md` como decisión explícita, no como olvido.
