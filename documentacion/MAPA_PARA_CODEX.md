# Mapa de ejecución para Codex

> Escrito por Dominus/Claude el 28/08/2026, al agotarse el límite semanal de
> Claude. Codex retoma como Dominus, abierto en el **raíz federado**
> (`QUANTUMHIVE FEDERADO`), donde `AGENTS.md` te da el rol. Leé también
> `documentacion/HILO_DE_CONTINUIDAD.md` (sección HANDOFF) y
> `documentacion/ERRORES_Y_TRAMPAS.md` (30 trampas) antes de tocar nada.

Rama de trabajo: `codex/fase-4-coordinacion-git`, pusheada. Último commit de
esta sesión: la corrección de Alibaba. 441 pruebas pasan
(`pytest pruebas/ --ignore=pruebas/test_nodo_quantum.py`).

---

## Estado de proveedores (verificado en vivo el 28/08)

| Proveedor | Cómo se usa | Estado |
|---|---|---|
| `azure-vps` (crédito quantumhive.vps) | OpenCode `-m azure-vps/gpt-41-mini` | ✅ anda (1.1 s) |
| `alibaba` (Qwen) | OpenCode `-m alibaba/qwen-max` | ✅ anda (1.8 s) |
| OpenCode free (`mimo`) | OpenCode `-m opencode/mimo-v2.5-free` | ✅ anda (36 s, $0) |
| AWS Bedrock | OpenCode `-m amazon-bedrock/us.anthropic.claude-sonnet-5` | ⛔ falta Model access (consola de Sergio) |
| Codex (ChatGPT Plus) | CLI Codex | ⏳ cuota semanal, se regenera |

Config de OpenCode: `~/.config/opencode/opencode.jsonc` (los 4 proveedores ya
declarados, claves por `${VAR}`, sin secretos incrustados).

---

## Decisiones de arquitectura ya tomadas (no re-litigar)

1. **OpenCode es el CLI universal de código.** Todas las nubes entran por
   OpenCode (`-m proveedor/modelo`). No hay un CLI por nube.
2. **La división es por costo, no por proveedor.** Cadena de respaldo:
   Codex/Claude (suscripción, gratis al margen) → OpenCode free ($0) →
   OpenCode nube con créditos (Azure/AWS/Alibaba).
3. **QuantumCore orquesta; los CLI son las manos.** No reimplementar código en
   QuantumCore: delegar todo al mejor worker.
4. **`dsh` (DeepSeek Harness) sale.** Redundante con OpenCode, es preview v0.1,
   nunca se enchufó. Sacar `AdaptadorHarness` para mantener todo liviano.
5. La cadena ya está construida y probada:
   `--agente codex:liviano --agente opencode:liviano` = probá Codex, y si se
   queda sin cuota, caé a OpenCode. El ejecutor cascadea solo (ver
   `EjecutorDeAgente`).

---

## Tareas, en orden

### A. Terminar la VM de Oracle (dev environment)

VM: `ssh -i ~/Downloads/ssh-key-2026-08-26.key ubuntu@150.136.89.118`.
Es **ARM64 (aarch64), sin GPU**. Ya tiene: base (git, python3, node v20, npm) y
**Claude Code**. Repo en `~/quantumhive/quantumcore-limpio`.

1. **Instalar OpenCode** (npm ya está; el conflicto del guion no aplica):
   ```
   npm install -g opencode-ai
   ```
   Verificar: `opencode --version`.
2. **Crear el venv de QuantumCore**:
   ```
   python3 -m venv ~/.local/share/quantumcore/entorno-python
   ~/.local/share/quantumcore/entorno-python/bin/pip install -r ~/quantumhive/quantumcore-limpio/herramientas/requirements.txt
   ```
3. **Credenciales — BLOQUEO de Sergio.** `.env.local` está gitignored y NO
   viaja. Sin las claves, ningún CEO corre proveedores. Sergio decide cómo
   llevarlas (scp del `.env.local` local a
   `~/.config/quantumcore/.env.local`, o un gestor). No copiar secretos sin su
   orden. Recordá el typo ya corregido: `DASHSCOPE_URL` va con `...gehuf1e9`.
4. **Autenticar los CLI en la VM** (interactivo, lo hace Sergio): `opencode
   auth login`, `codex` (login ChatGPT) si se usa Codex ahí.

Verificación final de la VM: `bash ~/preparar_vm_oracle.sh --solo-verificar`.

### B. Terminar el arreglo del npm del guion (delegado, pendiente)

En `herramientas/preparar_vm_oracle.sh`, la línea `apt-get install -y nodejs
npm` choca en Ubuntu 24.04 (`nodejs : Conflicts: npm`). Arreglo: instalar sólo
`nodejs` (NodeSource ya trae npm) o reusar node si es >=18. Delegarlo por la
cadena:
```
python herramientas/delegar.py quantumcore "Node sin chocar npm" --objetivo "..." --resultado "..." --tipo liviano
python herramientas/ceo_departamental.py quantumcore "<ruta>" --agente codex:liviano --agente opencode:liviano --un-ciclo
```
Verificar contra el repo, no contra lo que informe el CEO (trampa 21): que la
rama tenga commit real y que el diff toque el guion, no sólo `graphify-out/`.

### C. AWS Bedrock — BLOQUEO de Sergio (consola)

Cuenta `868733234966`, región `us-east-1`. Los buenos están disponibles:
Claude Sonnet 5 / Opus 5, DeepSeek v3.2, Qwen3-coder, Llama 4. Pasos:
1. Consola AWS → Bedrock → región **N. Virginia (us-east-1)**.
2. Menú izquierdo → **Model access** → **Modify**.
3. Habilitar: **Claude Sonnet 5** (recomendado primero), Opus 5, DeepSeek,
   Qwen3-coder. Anthropic/Meta/DeepSeek piden un formulario de caso de uso
   (una vez, rápido): *"internal developer tooling and code generation"*.
4. Al invocar en us-east-1 va con perfil de inferencia: `us.anthropic.claude-sonnet-5`
   (ya está así en la config de OpenCode).
5. Verificar: `python herramientas/estado_de_proveedores.py` → `aws-bedrock`
   pasa de FALLA a ANDA.

### D. Sacar el harness (limpieza)

Quitar `AdaptadorHarness` como clase de agente (`herramientas/ceo_departamental.py`,
`CLASES_DE_AGENTE`) y su adaptador, con sus pruebas. Es redundante con OpenCode.
Hacerlo con TDD, y correr la suite antes de confirmar.

---

## Infraestructura — decisiones (Sergio confirma)

- **Motor de voz:** si necesita GPU (TTS/STT neuronal en tiempo real) → va al
  **laptop con la 4070** (el de multimedia). Si es liviano/por API → dejarlo o
  Oracle (gratis). **Nunca a GCloud** salvo que precise GPU en la nube.
- **Cloud Run → Coolify:** migrar **servicio por servicio**, no todo de una.
  Lo estable e interno (orquestación, CEOs) → Oracle + Coolify ($0). Lo que
  autoescala o necesita alta disponibilidad pública → queda en Cloud Run.
  **Cuidado:** Oracle es ARM64 — cada imagen Docker debe compilar para ARM
  (multi-arch); una dependencia x86-only no arranca. Coolify necesita Docker,
  que en la VM todavía falta instalar.

---

## Bloqueos que sólo Sergio puede destrabar (consola)

- **AWS Bedrock:** habilitar Model access (sección C).
- **Azure:** aprobación de cuota de los modelos grandes (ya pedida).
- **Credenciales en la VM:** llevar `.env.local` (sección A.3).
- **Autenticar CLI en la VM:** `opencode auth login` / `codex` (sección A.4).
