# Graph Report - quantumcore-limpio  (2026-08-09)

## Corpus Check
- 29 files · ~23,330 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 287 nodes · 274 edges · 32 communities (27 shown, 5 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0f7e1f92`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- [[_COMMUNITY_Plan maestro y operación|Plan maestro y operación]]
- [[_COMMUNITY_Arquitectura federada|Arquitectura federada]]
- [[_COMMUNITY_Dependencias y guiones de la interfaz|Dependencias y guiones de la interfaz]]
- [[_COMMUNITY_Configuración TypeScript|Configuración TypeScript]]
- [[_COMMUNITY_Plan sencillo|Plan sencillo]]
- [[_COMMUNITY_Herramientas de desarrollo|Herramientas de desarrollo]]
- [[_COMMUNITY_Interfaz del panel|Interfaz del panel]]
- [[_COMMUNITY_Glosario operativo|Glosario operativo]]
- [[_COMMUNITY_Fases y puertas|Fases y puertas]]
- [[_COMMUNITY_Auditoría de Opus|Auditoría de Opus]]
- [[_COMMUNITY_Presentación del repositorio|Presentación del repositorio]]
- [[_COMMUNITY_Seguridad y control|Seguridad y control]]
- [[_COMMUNITY_Guía de la interfaz|Guía de la interfaz]]
- [[_COMMUNITY_Reglas para agentes|Reglas para agentes]]
- [[_COMMUNITY_Autoridad operativa|Autoridad operativa]]
- [[_COMMUNITY_Memoria federada|Memoria federada]]
- [[_COMMUNITY_Bus de eventos|Bus de eventos]]
- [[_COMMUNITY_Diseño base de la interfaz|Diseño base de la interfaz]]
- [[_COMMUNITY_Instrucción de auditoría|Instrucción de auditoría]]
- [[_COMMUNITY_Decisiones de federación|Decisiones de federación]]
- [[_COMMUNITY_Modelo de datos|Modelo de datos]]
- [[_COMMUNITY_Entorno Cloudflare|Entorno Cloudflare]]
- [[_COMMUNITY_Configuración ESLint|Configuración ESLint]]
- [[_COMMUNITY_Configuración Next|Configuración Next]]
- [[_COMMUNITY_Configuración PostCSS|Configuración PostCSS]]
- [[_COMMUNITY_Configuración Vite|Configuración Vite]]
- [[_COMMUNITY_Pruebas de interfaz|Pruebas de interfaz]]
- [[_COMMUNITY_Community 27|Community 27]]
- [[_COMMUNITY_Community 28|Community 28]]

## God Nodes (most connected - your core abstractions)
1. `Plan maestro de implementación federada de QuantumCore` - 27 edges
2. `compilerOptions` - 16 edges
3. `QuantumCore - Plan sencillo` - 16 edges
4. `Responsabilidad de cada pieza` - 13 edges
5. `21. Fases de implementación y puertas de avance` - 12 edges
6. `Glosario obligatorio de QuantumCore` - 9 edges
7. `QuantumCore` - 8 edges
8. `scripts` - 7 edges
9. `Arquitectura federada de QuantumCore` - 7 edges
10. `17. Seguridad y control` - 7 edges

## Surprising Connections (you probably didn't know these)
- `GET()` --calls--> `getDb()`  [EXTRACTED]
  interfaz/examples/d1/app/api/notes/route.ts → interfaz/db/index.ts
- `POST()` --calls--> `getDb()`  [EXTRACTED]
  interfaz/examples/d1/app/api/notes/route.ts → interfaz/db/index.ts

## Import Cycles
- None detected.

## Communities (32 total, 5 thin omitted)

### Community 0 - "Plan maestro y operación"
Cohesion: 0.05
Nodes (39): 10.1 Estados, 10.2 Reclamo seguro, 10.3 Aislamiento Git, 10. Coordinación de trabajos, agentes y ramas, 11. Conexión de agentes y herramientas, 12. GitHub App, 15. Arquitectura técnica inicial, 16. Interfaz interna (+31 more)

### Community 1 - "Arquitectura federada"
Cohesion: 0.10
Nodes (19): AdaptadorDeDepartamento, Arquitectura federada de QuantumCore, Base departamental, Bus de eventos, CEO departamental, Decisión, Despliegue inicial, Dominus (+11 more)

### Community 2 - "Dependencias y guiones de la interfaz"
Cohesion: 0.10
Nodes (19): dependencies, drizzle-orm, next, react, react-dom, react-loading-skeleton, engines, node (+11 more)

### Community 3 - "Configuración TypeScript"
Cohesion: 0.10
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 4 - "Plan sencillo"
Cohesion: 0.12
Nodes (16): Aceptación, Arquitectura inicial, Cómo se conecta el ecosistema, Definición, GitHub, Interfaz, Jerarquía, Memoria (+8 more)

### Community 5 - "Herramientas de desarrollo"
Cohesion: 0.12
Nodes (17): devDependencies, @cloudflare/vite-plugin, drizzle-kit, eslint, eslint-config-next, react-server-dom-webpack, tailwindcss, @tailwindcss/postcss (+9 more)

### Community 6 - "Interfaz del panel"
Cohesion: 0.12
Nodes (15): Anexo: estado de las correcciones, Auditoría de Opus sobre el plan maestro de QuantumCore, Cambios exactos propuestos al plan, Contradicciones, Contradicciones y decisiones faltantes, Decisiones faltantes, Elementos que deben simplificarse, Elementos que faltan (+7 more)

### Community 7 - "Glosario operativo"
Cohesion: 0.17
Nodes (7): Area, areas, conexiones, memorias, proyectos, Trabajo, trabajosIniciales

### Community 8 - "Fases y puertas"
Cohesion: 0.17
Nodes (12): 21. Fases de implementación y puertas de avance, Cobertura de componentes, Fase 0 - Auditoría y contrato rector, Fase 1 - Cimiento del plano de control, Fase 2 - Memoria y contexto, Fase 3 - Trabajos, eventos y NodoQuantum, Fase 4 - GitHub App y coordinación Git, Fase 5a - Piloto Fábrica Web, un trabajo (+4 more)

### Community 9 - "Auditoría de Opus"
Cohesion: 0.20
Nodes (9): Componentes, Conceptos operativos, Estados de un trabajo, Estados de una conexión, Eventos iniciales, Glosario obligatorio de QuantumCore, Memoria y conocimiento, Nombres propios que no se traducen (+1 more)

### Community 10 - "Presentación del repositorio"
Cohesion: 0.39
Nodes (8): chatGPTSignInPath(), chatGPTSignOutPath(), ChatGPTUser, getChatGPTUser(), isReservedAuthPath(), requireChatGPTUser(), safeDecodeURIComponent(), safeRelativeReturnPath()

### Community 11 - "Seguridad y control"
Cohesion: 0.22
Nodes (8): Abrir la demostración visual, Arquitectura federada, Documentación, Estado real, Mapa conceptual, QuantumCore, Regla de implementación, Responsabilidades del núcleo

### Community 12 - "Guía de la interfaz"
Cohesion: 0.43
Nodes (5): getDb(), notes, GET(), POST(), toRouteErrorMessage()

### Community 13 - "Reglas para agentes"
Cohesion: 0.29
Nodes (7): 17.1 Principios obligatorios, 17.2 Separación entre control y contenido, 17.3 Confianza y sensibilidad, 17.4 Acciones sensibles, 17.5 Efectos externos e idempotencia, 17.6 Credenciales y gasto, 17. Seguridad y control

### Community 14 - "Autoridad operativa"
Cohesion: 0.29
Nodes (6): Abrir en Windows, Estado real, Interfaz de QuantumCore, Próxima conexión, Qué incluye, Verificar el paquete

### Community 15 - "Memoria federada"
Cohesion: 0.33
Nodes (4): Calidad, Fronteras, Idioma obligatorio, Propósito

### Community 16 - "Bus de eventos"
Cohesion: 0.33
Nodes (6): 5.1 Sergio, 5.2 Dominus, 5.3 CEO departamental, 5.4 Subagente, 5.5 NodoQuantum, 5. Límites de autoridad

### Community 17 - "Diseño base de la interfaz"
Cohesion: 0.33
Nodes (6): 7.1 Diario de sesión, 7.2 Memoria colectiva departamental, 7.3 Memoria global de QuantumCore, 7.4 Promoción de memoria, 7.5 Búsqueda, 7. Memoria federada

### Community 18 - "Instrucción de auditoría"
Cohesion: 0.33
Nodes (6): 9.1 Objetivo, 9.2 Garantía realista, 9.3 Transporte entre departamentos y QuantumCore, 9.4 Sobre del evento, 9.5 Eventos iniciales, 9. Bus de eventos

### Community 19 - "Decisiones de federación"
Cohesion: 0.40
Nodes (3): geistMono, geistSans, metadata

### Community 20 - "Modelo de datos"
Cohesion: 0.40
Nodes (4): Instrucción de auditoría final para Opus, Instrucción lista para copiar, Interpretación del veredicto, Uso

### Community 21 - "Entorno Cloudflare"
Cohesion: 0.40
Nodes (5): 14.1 Plano central de QuantumCore, 14.2 Base mínima de cada departamento, 14.3 Reglas transversales, 14.4 Retención, 14. Modelo de datos inicial

### Community 22 - "Configuración ESLint"
Cohesion: 0.50
Nodes (4): 13. Enrutamiento de proveedores, modelos y nubes, Alcance inicial, Decisiones separadas, Registros

### Community 24 - "Configuración PostCSS"
Cohesion: 0.50
Nodes (3): Env, ExecutionContext, worker

## Knowledge Gaps
- **212 isolated node(s):** `sidebarWidths`, `articleWidths`, `ChatGPTUser`, `geistSans`, `geistMono` (+207 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Plan maestro de implementación federada de QuantumCore` connect `Plan maestro y operación` to `Fases y puertas`, `Reglas para agentes`, `Bus de eventos`, `Diseño base de la interfaz`, `Instrucción de auditoría`, `Entorno Cloudflare`, `Configuración ESLint`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Why does `21. Fases de implementación y puertas de avance` connect `Fases y puertas` to `Plan maestro y operación`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Why does `17. Seguridad y control` connect `Reglas para agentes` to `Plan maestro y operación`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **What connects `sidebarWidths`, `articleWidths`, `ChatGPTUser` to the rest of the system?**
  _212 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Plan maestro y operación` be split into smaller, more focused modules?**
  _Cohesion score 0.05 - nodes in this community are weakly interconnected._
- **Should `Arquitectura federada` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `Dependencias y guiones de la interfaz` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._