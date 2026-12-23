# Contexto del sistema federado QuantumHive

Actualizado: 18/12/2026. Este repo es público: acá no se listan los repos privados.
La versión completa está en la raíz local de la federación.
Fuentes: `herramientas/federacion.py`, README y contratos de cada repo, `git` y GitHub.

## En una frase

Cada carpeta es un módulo con su propio repo, memoria, base y grafo. QuantumCore
es el centro de coordinación y Dominus, su CEO general, reparte el trabajo.

## Qué hace Dominus

- Interpreta los objetivos de Sergio, busca el departamento responsable y le delega.
- No hace el trabajo del departamento ni dirige a cada subagente.
- Cada departamento tiene un CEO que planifica, reparte, valida y le informa sólo
  bloqueos, riesgos, hitos y métricas.
- Una sesión abierta en la raíz de la federación actúa como Dominus.

Delegar (parado en este repo): `python herramientas/delegar.py --listar`
muestra la cola; `delegar.py <codigo> "<título>" --objetivo ... --resultado ...` deja
el pedido; `ceo_departamental.py <codigo> "<ruta>" --agente CLASE:TIPO --un-ciclo` lo ejecuta.

## Módulos con repo en GitHub (organización CEO-QUANTUMHIVE)

| Carpeta | Departamento | Repo | Visibilidad | Qué es |
|---|---|---|---|---|
| `quantumcore-limpio` | `quantumcore` | QUANTUM-CORE-420 | público | Centro de coordinación: Dominus, cola, memoria global, proveedores |
| `quantumcore-opencode-windows` | `quantumcore` | QUANTUM-CORE-420 | público | Worktree del anterior, no es otro módulo |
| `quantum-asistente-trader` | `asistente-trader` | quantum-asistente-trader | público | App de Windows con agente de voz, TradingView y MT5 |
| `FABRICA-DE-AGENTES` | `fabrica-de-agentes` | FABRICA-DE-AGENTES | público | Crea agentes conversacionales para negocios (web, voz, mensajería) |
| `FABRICA DE WEBS` | `fabrica-de-webs` | webs-inteligentes | público | Sitios web para negocios |
| `FABRICA DE AVATARES/FABRICA-DE-AVATARES` | `fabrica-de-avatares` | FABRICA-DE-AVATARES | público | Reproductor y herramientas del avatar |
| `FABRICA DE AVATARES/CATALOGO-VIIVO` | `catalogo-viivo` | CATALOGO-VIIVO | público | Catálogo Vivo, producto que usa el avatar |
| `INTELIGENCIA COMERCIAL SCRAP` | `inteligencia-comercial` | INTELIGENCIA-COMERCIAL-SCRAP | público | Busca e investiga negocios y sugiere qué venderles |
| `SOLO-MOTOR-DE-VOZ` | `motor-de-voz` | SOLO-MOTOR-DE-VOZ- | público | Manual con código de referencia para voz; no es una dependencia |
| `pagina-web-landing-quantumhive` | `pagina-web-landing` | pagina-web-landing-quantumhive | público | Landing de QuantumHive |
| `APP-BIBLIOTECA-INTELIGENTE` | `biblioteca-inteligente`, componente `app-pwa` (falta aplicar la migración y vincular) | app-biblioteca-inteligente- | público | App web (PWA) de la Biblioteca |

Además hay departamentos en repos privados, entre ellos Biblioteca Inteligente
(conocimiento externo) e Inteligencia Interna (registro de lo que QuantumHive hace).
También hay material que existe sólo en la PC de Sergio. Si una tarea los necesita,
pedile a Sergio el nombre y el acceso.

## Cómo se conectan

- **Dominus y los CEO:** por la cola de trabajos en la base de QuantumCore. Cada
  departamento consulta hacia el centro; el centro no necesita llegar a él.
- **Varios repositorios por departamento:** `herramientas/vincular_repositorio.py`
  suma un componente con su repositorio a un departamento existente, sin tocar
  su CEO ni su conexión principal (migración `20261223010000`). Los trabajos
  delegados siguen yendo al repositorio principal; elegir componente al delegar
  todavía no existe. `equipar_departamento.py` toma el repositorio del
  `git remote` de la ruta o de `--repositorio`.
- **`AdaptadorDeDepartamento`:** contrato para describir, consultar o accionar un
  módulo. Está en el código de QuantumCore, Biblioteca Inteligente e Inteligencia Interna.
- **Inteligencia Comercial a las Fábricas:** entrega fichas de negocios. Fábrica de
  Agentes tiene en su código la conexión con el Perfilador.
- **Motor de Voz:** el Trader y Fábrica de Agentes llevan su propia copia adaptada.
- **Avatares a Catálogo Vivo:** el catálogo consume el avatar como módulo.

Lo que está escrito en contratos o README no prueba que funcione de punta a punta:
QuantumCore declara su recorrido real de la Fase 5a como no ejecutado.

## Dónde está la documentación

| Documento | Para qué |
|---|---|
| `documentacion/ARQUITECTURA.md` | **Arquitectura del proyecto entero** |
| `README.md` | Presentación y mapa conceptual |
| `documentacion/PLAN_MAESTRO_IMPLEMENTACION.md` | Detalle vinculante |
| `documentacion/ESTADO_ACTUAL_Y_CONTINUIDAD.md` | Estado (fechado en agosto) |
| `CLAUDE.md` y `AGENTS.md` de la raíz | Reglas de Dominus; la tabla de módulos es del 27/08 y está vieja |
| `.quantumhive/CONTRATO_CEO.md` de cada módulo | Reglas de su CEO |

## Estado al 18/12/2026

- Asistente Trader: lo último está en `quantumcore/ajustes-mt5-orbe-voz` (`fa578e5`).
  `main` sigue en `1134ea8` hasta unir y probar `feat/vision-qwen-mt5`.
- Para entender un repo, usá su propio `graphify-out/`. No hay un grafo único versionado.
