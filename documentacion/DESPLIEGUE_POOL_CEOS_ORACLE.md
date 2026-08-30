# Pool persistente de CEO/OpenCode en Oracle

Las aplicaciones Desktop locales son cabinas de dirección. `delegar.py` deja
trabajos en la cola durable y los procesos de esta guía los reclaman y ejecutan
en Oracle. Repositorios, OpenCode, pruebas y worktrees quedan dentro de la VM.

No se usa `AdaptadorAgenteSSH`: el CEO corre directamente en Oracle y mantiene
la conexión saliente prevista por `NodoQuantum`.

## Qué instala

`herramientas/despliegue/instalar_pool_ceos_oracle.sh` instala para el usuario
`ubuntu`:

- una plantilla de servicio `systemd` de usuario;
- el ejecutor validado del CEO;
- un archivo no secreto por instancia en
  `~/.config/quantumcore/trabajadores/`.
- un perfil OpenCode aislado por worker, indicado con `--perfil-opencode`.

La configuración privada continúa únicamente en
`~/.config/quantumcore/.env.local`. El instalador no la copia ni la imprime.
La autenticación Alibaba vive separada en el `auth.json` privado de cada
perfil OpenCode; el endpoint custom vive en el `opencode.jsonc` mínimo del
perfil y tampoco se pasa por la línea de comandos.

Por defecto el servicio queda **instalado e inactivo**. `--activar` es una
decisión explícita y además habilita la persistencia del usuario mediante
`loginctl enable-linger`.

## Preparar el perfil aislado de OpenCode

Cada perfil vive bajo
`~/.local/share/quantumcore/perfiles-opencode/NOMBRE/` y separa configuración,
autenticación, datos, estado y caché. Así los workers no heredan el perfil
global de Desktop, sus plugins ni su base de sesiones.

Para el perfil `alibaba-qwen`:

```bash
PERFIL="$HOME/.local/share/quantumcore/perfiles-opencode/alibaba-qwen"
install -d -m 700 \
  "$PERFIL/config/opencode" \
  "$PERFIL/data/opencode" \
  "$PERFIL/state" \
  "$PERFIL/cache" \
  "$PERFIL/directorio"

export XDG_CONFIG_HOME="$PERFIL/config"
export XDG_DATA_HOME="$PERFIL/data"
export XDG_STATE_HOME="$PERFIL/state"
export XDG_CACHE_HOME="$PERFIL/cache"
export OPENCODE_CONFIG_DIR="$PERFIL/directorio"
```

Copiar la configuración mínima versionada
`herramientas/despliegue/opencode-alibaba-minimo.jsonc` a
`$PERFIL/config/opencode/opencode.jsonc` y autenticar ese perfil con
`opencode auth login`. La autenticación queda en
`$PERFIL/data/opencode/auth.json`; no debe pegarse en la orden del servicio ni
copiarse a la documentación. El instalador comprueba ambos archivos y ejecuta
`opencode auth list` sin mostrar su salida.

El lanzador fija las variables XDG del perfil, desactiva plugins, MCP, descarga
de LSP e integración con Claude Code, y el adaptador invoca `opencode --pure
run`. El proceso no depende de `source .env.local`.

`.env.local` no se carga con `source`: contiene configuración para Python y no
se considera un archivo Bash seguro.

## Instalar un worker sin iniciarlo

Desde el checkout de QuantumCore en Oracle:

```bash
bash herramientas/despliegue/instalar_pool_ceos_oracle.sh \
  --instancia fabrica-liviano-01 \
  --departamento fabrica-de-agentes \
  --carril liviano \
  --modelo alibaba/qwen-plus \
  --perfil-opencode alibaba-qwen \
  --directorio-quantumcore "$HOME/quantumhive/quantumcore-limpio" \
  --directorio-repositorio "$HOME/quantumhive/FABRICA-DE-AGENTES"
```

La misma orden puede repetirse: si la configuración coincide, no cambia nada.
Si existe con otros valores, se detiene y exige `--actualizar`.

Antes de activar, revisar:

```bash
systemctl --user cat quantumcore-ceo-departamental@fabrica-liviano-01.service
systemd-analyze --user verify quantumcore-ceo-departamental@fabrica-liviano-01.service
```

## Activación explícita

Repetir la instalación agregando `--actualizar --activar`. El servicio queda
habilitado para volver después de un reinicio de la VM.

Controles operativos:

```bash
systemctl --user status quantumcore-ceo-departamental@fabrica-liviano-01.service
journalctl --user -u quantumcore-ceo-departamental@fabrica-liviano-01.service -f
```

Detenerlo no borra la configuración ni los commits:

```bash
systemctl --user stop quantumcore-ceo-departamental@fabrica-liviano-01.service
```

## Paralelismo

Cada instancia ejecuta un trabajo por vez. Varias instancias pueden atender el
mismo departamento y tipo: `reclamar_trabajo` filtra atómicamente por el
`tipo_trabajo` que atiende cada proceso antes de usar `FOR UPDATE SKIP LOCKED`,
por lo que cada worker toma una fila compatible y distinta. Un worker de
`liviano` no reserva ni rechaza accidentalmente una tarea `pesada`.

Usar nombres distintos y modelos explícitos, por ejemplo:

- `fabrica-liviano-01` con un modelo gratuito;
- `fabrica-liviano-02` con otro modelo gratuito;
- `fabrica-pruebas-01` para el carril `pruebas`;
- `trader-pesado-01` para otro departamento.

Esto aporta ejecución paralela. El fallback dinámico entre varios modelos de
OpenCode es otra capa: actualmente, el worker que reclama un trabajo es quien
lo termina o informa el fallo.

## Límites y recuperación

Cada instancia tiene:

- reinicio automático después de 15 segundos;
- máximo de dos CPU lógicas;
- aviso de presión de memoria a 2 GB y límite de 3 GB;
- máximo de 256 tareas/procesos y 4096 archivos abiertos;
- 45 segundos para apagado ordenado mediante `SIGINT`;
- sistema base de sólo lectura, con escritura limitada al `HOME` y a su `/tmp`
  privado.

El adaptador OpenCode mantiene además el límite de 1800 segundos por trabajo.
Los valores iniciales son conservadores para alojar varios workers; antes de
aumentarlos hay que medir RAM y compilaciones reales en Oracle.
