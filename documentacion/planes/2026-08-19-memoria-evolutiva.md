# Memoria evolutiva de QuantumHive

Fecha: 19 de agosto de 2026.
Rama: `codex/fase-4-coordinacion-git`.

---

## 1. La visión

QuantumHive es un sistema federado, una colmena:

- Cada **departamento** es una federación autónoma que **publica todo al bus**
  (`eventos`), y el bus lo **almacena todo**.
- **Dominus es la memoria general** de todo: lee el bus, sabe qué contexto y
  qué tarea tiene cada departamento, y reparte trabajo.
- Cada **CEO es un Hermes**: un hub que coordina sub-agentes —codificadores y,
  a futuro, los que atienden al público—.

La memoria tiene que ser **evolutiva**: se actualiza constantemente, no sufre
de Alzheimer —lo viejo no se borra, pasa a historia—, y nada queda inborrable.

---

## 2. El problema actual

La base modela la memoria al revés de esta visión:

1. Tres triggers `*_historial_inmutable` prohíben actualizar o borrar
   `resumenes_departamento`, `memorias_globales` y `decisiones_globales`.
2. No existe camino de memoria de departamento a memoria general: la tabla
   `memorias_globales` no tiene función de alta.
3. La ceremonia de "elevar confianza" (`validar_memoria_global` prohíbe subir
   de `validada_departamento` a `validada_global`) traba el reflejo entre
   niveles.

---

## 3. Decisiones de diseño

1. **Mutable con historia.** Actualizar = la versión vigente pasa a historia
   (se le pone `vigente_hasta = now()`) y se escribe la nueva. Nada se pierde.
2. **Reflejo automático.** Cuando un CEO publica memoria, se emite
   `memoria.promovida` —tipo ya definido en `eventos`, hoy sin emitir— y la
   memoria general se consolida sola. No hay que hacerlo a mano.
3. **Sin borrado automático.** La memoria es texto (máx. 20.000 caracteres por
   fila): conservar miles de versiones son pocos MB. Borrar es un **selector
   manual**, sólo del usuario autoridad (Sergio), que elige qué se borra.
4. **Es todo uno.** El CEO valida lo suyo, Dominus valida la general. Se saca
   la ceremonia de confianza entre niveles.

---

## 4. Permisos

| Acción | Quién |
|---|---|
| Actualizar memoria de un departamento | el CEO vigente de ese departamento |
| Armar / actualizar la memoria general | el usuario autoridad (Sergio) o Dominus (admin global) |
| Revertir a una versión anterior | el que puede actualizar esa memoria |
| Borrar una versión puntual (selector) | sólo el usuario autoridad (Sergio) |

---

## 5. Cambios de esquema

1. Eliminar los triggers `resumenes_historial_inmutable`,
   `memorias_historial_inmutable` y `decisiones_historial_inmutable`.
2. Permitir actualizar metadatos (`vigente_hasta`, `estado`) para archivar una
   versión; el contenido se conserva en su fila.
3. Relajar `validar_memoria_global`: quitar el cheque «promover no eleva la
   confianza» para el camino de Dominus —el validador global SÍ eleva—.

---

## 6. Funciones nuevas

1. `actualizar_memoria_departamento(...)` — el CEO escribe la versión nueva y
   archiva la anterior.
2. `armar_memoria_global(...)` — consolida la general desde los resúmenes de
   departamento vigentes. Se dispara con `memoria.promovida`.
3. `revertir_memoria(...)` — reactiva una versión archivada.
4. `borrar_memoria(...)` — selector manual, sólo el usuario autoridad.

---

## 7. Frontera con la Fábrica de Agentes

- La memoria de QuantumCore —departamentos y general— es **interna**: es el
  cerebro de QuantumHive para uso propio. Este repositorio sólo hace eso.
- Los agentes que atienden al público **no son parte de QuantumCore**: salen
  de la **Fábrica de Agentes**, que es otro producto. El primer cliente de esa
  fábrica somos nosotros: nuestra landing, nuestro agente y Sergio usando el
  sistema.
