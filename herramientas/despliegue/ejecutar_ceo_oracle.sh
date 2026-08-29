#!/usr/bin/env bash

# Ejecuta un CEO departamental dentro de la VM de Oracle.
#
# systemd carga la configuración no secreta de la instancia y este envoltorio
# valida el entorno antes de reemplazarse por el proceso Python persistente.
# La conexión de QuantumCore vive en .env.local y Alibaba en el auth.json del
# perfil OpenCode; ambos quedan fuera de esta configuración y de la orden.

set -Eeuo pipefail
umask 077

INSTANCIA="${1:-}"

fallar() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

exigir_variable() {
    local nombre="$1"
    [[ -n "${!nombre:-}" ]] || fallar "Falta la variable de configuración $nombre."
}

[[ -n "$INSTANCIA" ]] || fallar "Falta el nombre de la instancia systemd."
[[ $EUID -ne 0 ]] || fallar "El worker debe correr como usuario sin privilegios."

for variable in DEPARTAMENTO CARRIL MODELO PERFIL_OPENCODE DIRECTORIO_QUANTUMCORE DIRECTORIO_REPOSITORIO; do
    exigir_variable "$variable"
done

case "$CARRIL" in
    liviano|pesado|pruebas) ;;
    *) fallar "Carril no autorizado: $CARRIL." ;;
esac

[[ "$DEPARTAMENTO" =~ ^[a-z0-9][a-z0-9_-]{0,62}$ ]] || \
    fallar "Código de departamento inválido."
[[ "$MODELO" =~ ^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}$ ]] || \
    fallar "Identificador de modelo inválido."
[[ "$PERFIL_OPENCODE" =~ ^[a-z0-9][a-z0-9_-]{0,62}$ ]] || \
    fallar "Perfil de OpenCode inválido."
[[ "$DIRECTORIO_QUANTUMCORE" = /* && "$DIRECTORIO_REPOSITORIO" = /* ]] || \
    fallar "Los directorios deben ser rutas absolutas."
[[ -f "$DIRECTORIO_QUANTUMCORE/herramientas/ceo_departamental.py" ]] || \
    fallar "No se encontró ceo_departamental.py en $DIRECTORIO_QUANTUMCORE."
[[ -d "$DIRECTORIO_REPOSITORIO/.git" ]] || \
    fallar "$DIRECTORIO_REPOSITORIO no es el checkout principal de un repositorio Git."
[[ -r "$DIRECTORIO_QUANTUMCORE/.env.local" ]] || \
    fallar "Falta la configuración privada enlazada en QuantumCore."

ENTORNO_PYTHON="$HOME/.local/share/quantumcore/entorno-python/bin/python"
[[ -x "$ENTORNO_PYTHON" ]] || fallar "Falta el entorno Python de QuantumCore."

export PATH="$HOME/.local/share/npm/bin:$PATH"
command -v opencode >/dev/null 2>&1 || fallar "OpenCode no está instalado para este usuario."
command -v timeout >/dev/null 2>&1 || fallar "Falta la utilidad timeout."

# Cada worker tiene configuración, autenticación y estado propios. Esto evita
# heredar el perfil Desktop/global, cargar plugins innecesarios o compartir la
# base de sesiones entre procesos paralelos.
RAIZ_PERFIL="$HOME/.local/share/quantumcore/perfiles-opencode/$PERFIL_OPENCODE"
export XDG_CONFIG_HOME="$RAIZ_PERFIL/config"
export XDG_DATA_HOME="$RAIZ_PERFIL/data"
export XDG_STATE_HOME="$RAIZ_PERFIL/state"
export XDG_CACHE_HOME="$RAIZ_PERFIL/cache"
export OPENCODE_CONFIG_DIR="$RAIZ_PERFIL/directorio"
export OPENCODE_DISABLE_DEFAULT_PLUGINS=1
export OPENCODE_DISABLE_PLUGINS=1
export OPENCODE_DISABLE_MCP=1
export OPENCODE_DISABLE_LSP_DOWNLOAD=1
export OPENCODE_DISABLE_CLAUDE_CODE=1
unset OPENCODE_CONFIG_CONTENT

if [[ -s "$XDG_CONFIG_HOME/opencode/opencode.jsonc" ]]; then
    export OPENCODE_CONFIG="$XDG_CONFIG_HOME/opencode/opencode.jsonc"
elif [[ -s "$XDG_CONFIG_HOME/opencode/opencode.json" ]]; then
    export OPENCODE_CONFIG="$XDG_CONFIG_HOME/opencode/opencode.json"
else
    fallar "El perfil $PERFIL_OPENCODE no tiene opencode.json u opencode.jsonc."
fi

[[ -s "$XDG_DATA_HOME/opencode/auth.json" ]] || \
    fallar "El perfil $PERFIL_OPENCODE no tiene autenticación propia."
[[ -d "$OPENCODE_CONFIG_DIR" ]] || \
    fallar "El perfil $PERFIL_OPENCODE no tiene directorio de configuración."

# No imprime proveedores ni credenciales: sólo comprueba que OpenCode pueda
# leer el almacén de autenticación aislado y terminar dentro de un plazo corto.
timeout 20s opencode auth list >/dev/null 2>&1 || \
    fallar "OpenCode no pudo leer la autenticación del perfil $PERFIL_OPENCODE."

cd -- "$DIRECTORIO_QUANTUMCORE"

printf 'Iniciando worker Oracle %s\n' "$INSTANCIA"
printf '  departamento  %s\n' "$DEPARTAMENTO"
printf '  carril        %s\n' "$CARRIL"
printf '  modelo        %s\n' "$MODELO"
printf '  perfil        %s\n' "$PERFIL_OPENCODE"
printf '  repositorio   %s\n' "$DIRECTORIO_REPOSITORIO"

exec "$ENTORNO_PYTHON" \
    "$DIRECTORIO_QUANTUMCORE/herramientas/ceo_departamental.py" \
    "$DEPARTAMENTO" \
    "$DIRECTORIO_REPOSITORIO" \
    --agente "opencode:$CARRIL" \
    --modelo "$MODELO"
