# Instrucción de auditoría final para Opus

## Uso

Entregar a Opus este repositorio completo o, como mínimo, los siguientes archivos:

1. `README.md`
2. `documentacion/PLAN_MAESTRO_IMPLEMENTACION.md`
3. `documentacion/PLAN_SIMPLE_QUANTUMCORE.md`
4. `documentacion/ARQUITECTURA.md`
5. `documentacion/GLOSARIO.md`
6. `documentacion/AUDITORIA_OPUS.md`

Si Opus también recibe la aplicación histórica, debe tratarla únicamente como evidencia para evaluar el plan de rescate. No debe confundirla con el nuevo QuantumCore ni proponer una fusión completa.

## Instrucción lista para copiar

```text
Actuá como arquitecto principal, auditor de sistemas distribuidos y revisor de seguridad. Reauditá el plan corregido de QuantumCore que acompaña esta instrucción. No implementes código y no reescribas todo el plan por preferencia personal.

Contexto esencial:

- QuantumCore será el centro operativo interno de QuantumHive.
- Sergio es la autoridad final.
- Dominus es el CEO general y coordina a los CEO departamentales.
- Cada departamento conserva CEO, subagentes, repositorio, base de dominio, memoria colectiva y grafo Graphify propios.
- QuantumCore conserva el plano de control global, la memoria promovida, trabajos entre departamentos, eventos, métricas, proveedores, nubes, nodos, permisos y auditoría.
- La prioridad es una arquitectura simple, liviana, empaquetable, segura y escalable para un fundador único; no una infraestructura empresarial sobredimensionada.
- Existe una aplicación histórica con piezas útiles y problemas de peso, estado simulado y seguridad. El plan propone rescate selectivo, no fusión total.
- La interfaz actual de la rama limpia es una demostración visual, no una aplicación operativa.
- Tu auditoría anterior emitió `APROBADO CON CAMBIOS`. `AUDITORIA_OPUS.md` contiene ahora el informe completo y su anexo reevalúa que la Fase 1 puede comenzar cuando Sergio apruebe la versión 2.

Antes de una revisión general, verificá de forma explícita:

- que el transporte bidireccional del bus ya define identidad, recorrido, confirmación, idempotencia y reconciliación;
- que el esquema central incluye registros de recursos, contratos, Git, efectos externos y bandeja de salida;
- que el contenido no confiable no puede convertirse en control ni ampliar permisos;
- que Cloud Run puede escalar a cero sin detener la recuperación durable;
- que la identidad de escritura Git existe y no permite escribir directamente en la rama principal;
- que `NodoQuantum` contiene realmente al agente y no disfraza comandos arbitrarios como una capacidad;
- que aprobaciones, revocaciones, efectos externos, clasificaciones y límites de gasto tienen conducta comprobable.

Indicá los identificadores exactos de tus hallazgos anteriores y marcá cada uno como `cerrado`, `parcial` o `abierto`. Si cambia la reevaluación del anexo, explicá qué mecanismo o puerta sigue siendo insuficiente.

Tu misión es intentar demostrar que el plan fallará antes de aprobarlo. No lo elogies ni supongas que algo está resuelto sólo porque aparece nombrado. Exigí mecanismos implementables, límites claros y pruebas verificables.

Auditá como mínimo:

1. Coherencia de alcance
   - contradicciones entre autonomía departamental y autoridad central;
   - funciones que convertirían QuantumCore en un basurero o monolito de dominio;
   - duplicaciones entre memoria, eventos, base, grafo y metagrafo;
   - decisiones abiertas que impidan comenzar.

2. Autoridad y coordinación multiagente
   - límites de Sergio, Dominus, CEO departamental, subagente y NodoQuantum;
   - delegación, revisión, integración y resolución de conflictos;
   - aislamiento de ramas y espacios de trabajo;
   - riesgo de dos agentes actuando sobre el mismo recurso;
   - incorporación de Codex, Claude Code y OpenCode sin copiar y pegar contexto.

3. Memoria federada
   - propiedad, aislamiento, promoción, procedencia, vigencia y corrección;
   - contaminación de contexto y filtración entre departamentos;
   - recuperación de una sesión nueva;
   - separación entre decisiones explícitas y razonamiento privado;
   - suficiencia de Postgres y pgvector para la primera versión.

4. Sistemas distribuidos
   - patrón de bandeja de salida y entrada;
   - entrega al menos una vez, idempotencia y correlación;
   - reservas, señales de actividad, reintentos y vencimientos;
   - eventos duplicados, fuera de orden o incompatibles;
   - reproducción y reconciliación;
   - procesos que todavía podrían perder estado al reiniciar;
   - realismo de la expresión "sincronización como un reloj suizo".

5. Seguridad
   - identidad de personas, agentes, CEO, nodos y servicios;
   - privilegio mínimo y separación de ámbitos;
   - RLS, secretos, webhooks, auditoría y aprobaciones;
   - GitHub App privada y permisos iniciales;
   - NodoQuantum y riesgo de ejecución remota;
   - acciones sensibles, revocación y recuperación;
   - cualquier camino que permita ejecutar texto libre o código dinámico.

6. Datos y contratos
   - suficiencia y exceso del modelo de datos propuesto;
   - identificadores globales y propiedad de registros;
   - versionado de eventos, adaptadores y esquemas;
   - compatibilidad entre departamentos con bases diferentes;
   - migraciones, retención, corrección y auditoría.

7. Rendimiento y operación
   - riesgo de repetir la lentitud de la aplicación histórica;
   - consultas, paginación, carga bajo demanda y trabajo asíncrono;
   - viabilidad de una interfaz y API iniciales en Cloud Run;
   - Supabase como plano de control;
   - observabilidad, costos, respaldo y restauración;
   - puntos únicos de fallo y comportamiento degradado.

8. Escalabilidad sin sobrediseño
   - si el monolito modular inicial es suficiente;
   - si se omite alguna capacidad imprescindible;
   - si Kafka, Redis, Kubernetes o microservicios están correctamente pospuestos;
   - señales medibles que justificarían separar infraestructura;
   - viabilidad para un fundador único con bajo costo operativo.

9. Migración desde la aplicación histórica
   - qué piezas pueden rescatarse sin heredar acoplamiento;
   - qué piezas deben reescribirse obligatoriamente;
   - dependencias o datos que el plan podría olvidar;
   - riesgo de migrar simulaciones, secretos o ejecución insegura;
   - reversibilidad y conservación de los originales.

10. Plan de fases y prueba integral
    - dependencias y orden de las fases;
    - si cada puerta es objetiva y comprobable;
    - si el piloto Fábrica Web prueba la arquitectura real;
    - si el segundo departamento demuestra federación;
    - casos de fallo que faltan;
    - criterio exacto para declarar operativo el sistema.

Reglas de la auditoría:

- Citá la sección exacta del plan que respalda cada hallazgo.
- No inventes requisitos comerciales no solicitados.
- Diferenciá un defecto real de una mejora opcional.
- No propongas tecnología adicional sin demostrar el problema que resuelve y el momento en que sería necesaria.
- Considerá la realidad operativa: fundador único, necesidad de bajo costo, aplicaciones ya existentes y varios agentes trabajando en máquinas y herramientas distintas.
- Si falta evidencia del código histórico, marcala como "requiere verificación"; no la presentes como hecho.
- Una observación crítica debe incluir una corrección concreta y el criterio para verificarla.
- No apruebes si queda un camino de ejecución irrestricta, pérdida silenciosa de trabajo, filtración de memoria o autoridad ambigua.

Formato obligatorio de respuesta:

# Veredicto
Uno de estos valores exactos:
- APROBADO
- APROBADO CON CAMBIOS
- RECHAZADO

Incluí una justificación de no más de diez líneas.

# Hallazgos bloqueantes P0
Tabla con:
- identificador;
- sección afectada;
- problema;
- escenario de fallo;
- cambio obligatorio;
- prueba de aceptación.

# Hallazgos altos P1
Misma tabla.

# Hallazgos medios P2
Misma tabla.

# Contradicciones y decisiones faltantes
Lista concreta. Si no hay, decilo explícitamente.

# Elementos que deben simplificarse
Señalá piezas que aportan complejidad sin valor para la primera versión.

# Elementos que faltan
Incluí sólo los necesarios para seguridad, durabilidad, operación o la prueba integral.

# Evaluación por dimensión
Otorgá una puntuación de 0 a 10 y una justificación breve para:
- claridad de alcance;
- aislamiento departamental;
- coordinación multiagente;
- memoria federada;
- durabilidad y recuperación;
- seguridad;
- rendimiento;
- operabilidad para un fundador único;
- capacidad de evolución;
- calidad de las puertas de fase.

# Cambios exactos propuestos al plan
Escribí modificaciones puntuales por sección. No reescribas el documento entero.

# Puerta de inicio
Respondé de forma inequívoca:
- PUEDE COMENZAR FASE 1
o
- NO PUEDE COMENZAR FASE 1

Si no puede comenzar, enumerá el conjunto mínimo de correcciones bloqueantes.

# Prueba final recomendada
Describí una única prueba de punta a punta que, si pasa, demuestre que el primer incremento es realmente operativo.
```

## Interpretación del veredicto

- `APROBADO`: no existen hallazgos P0 ni P1 pendientes; se puede pedir la aprobación de Sergio.
- `APROBADO CON CAMBIOS`: el diseño es viable, pero las correcciones señaladas deben incorporarse antes de implementar la fase afectada.
- `RECHAZADO`: existe un defecto estructural o de seguridad que requiere revisar la decisión de arquitectura.

La implementación no comienza solamente porque la puntuación promedio sea alta. Cualquier P0 sin resolver mantiene cerrada la Fase 1.
