#!/usr/bin/env bash

# Instala, sin activar por defecto, una instancia persistente de CEO/OpenCode.
#
# La instancia contiene únicamente metadatos de enrutamiento. La conexión de
# QuantumCore permanece en .env.local; Alibaba vive en el auth.json privado del
# perfil OpenCode. Ningún secreto se copia a la unidad ni se imprime.

set -Eeuo pipefail
umask 077

INSTANCIA=""
DEPARTAMENTO=""
CARRIL=""
MODELO=""
PERFIL_OPENCODE=""
DIRECTORIO_QUANTUMCORE=""
DIRECTORIO_REPOSITORIO=""
ACTUALIZAR=0
ACTIVAR=0
ARCHIVO_TEMPORAL=""

RUTA_ORIGEN="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
NOMBRE_UNIDAD="quantumcore-ceo-departamental@.service"

mostrar_ayuda() {
    cat <<'AYUDA'
Uso:
  bash herramientas/despliegue/instalar_pool_ceos_oracle.sh \
    --instancia NOMBRE \
    --departamento CODIGO \
    --carril liviano|pesado|pruebas \
    --modelo PROVEEDOR/MODELO \
    --perfil-opencode NOMBRE \
    --directorio-quantumcore RUTA \
    --directorio-repositorio RUTA \
    [--actualizar] [--activar]

La instalación no activa ni inicia servicios salvo que se indique --activar.
Sin esa bandera, el worker queda instalado e inactivo.
Cada instancia es un worker independiente; varias instancias permiten tomar
trabajos distintos en paralelo gracias a la cola durable de QuantumCore.

La configuración de la instancia no acepta secretos. QuantumCore usa
~/.config/quantumcore/.env.local y OpenCode usa el auth.json privado del perfil.
AYUDA
}

fallar() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

limpiar_temporal() {
    if [[ -n "$ARCHIVO_TEMPORAL" && -e "$ARCHIVO_TEMPORAL" ]]; then
        rm -f -- "$ARCHIVO_TEMPORAL"
    fi
}
trap limpiar_temporal EXIT

valor_sin_saltos() {
    local nombre="$1"
    local valor="$2"
    [[ "$valor" != *$'\n'* && "$valor" != *$'\r'* ]] || \
        fallar "$nombre contiene saltos de línea."
}

imprimir_variable() {
    local nombre="$1"
    local valor="$2"
    valor_sin_saltos "$nombre" "$valor"
    valor="${valor//\\/\\\\}"
    valor="${valor//\"/\\\"}"
    printf '%s="%s"\n' "$nombre" "$valor"
}

esta_bajo_home() {
    local ruta="$1"
    [[ "$ruta" == "$HOME" || "$ruta" == "$HOME"/* ]]
}

while (($#)); do
    case "$1" in
        --instancia)
            (($# >= 2)) || fallar "Falta el valor de --instancia."
            INSTANCIA="$2"; shift 2 ;;
        --departamento)
            (($# >= 2)) || fallar "Falta el valor de --departamento."
            DEPARTAMENTO="$2"; shift 2 ;;
        --carril)
            (($# >= 2)) || fallar "Falta el valor de --carril."
            CARRIL="$2"; shift 2 ;;
        --modelo)
            (($# >= 2)) || fallar "Falta el valor de --modelo."
            MODELO="$2"; shift 2 ;;
        --perfil-opencode)
            (($# >= 2)) || fallar "Falta el valor de --perfil-opencode."
            PERFIL_OPENCODE="$2"; shift 2 ;;
        --directorio-quantumcore)
            (($# >= 2)) || fallar "Falta el valor de --directorio-quantumcore."
            DIRECTORIO_QUANTUMCORE="$2"; shift 2 ;;
        --directorio-repositorio)
            (($# >= 2)) || fallar "Falta el valor de --directorio-repositorio."
            DIRECTORIO_REPOSITORIO="$2"; shift 2 ;;
        --actualizar)
            ACTUALIZAR=1; shift ;;
        --activar)
            ACTIVAR=1; shift ;;
        --ayuda|-h)
            mostrar_ayuda; exit 0 ;;
        *)
            fallar "Opción desconocida «$1». Usá --ayuda." ;;
    esac
done

[[ -n "$INSTANCIA" ]] || fallar "Falta --instancia."
[[ -n "$DEPARTAMENTO" ]] || fallar "Falta --departamento."
[[ -n "$CARRIL" ]] || fallar "Falta --carril."
[[ -n "$MODELO" ]] || fallar "Falta --modelo."
[[ -n "$PERFIL_OPENCODE" ]] || fallar "Falta --perfil-opencode."
[[ -n "$DIRECTORIO_QUANTUMCORE" ]] || fallar "Falta --directorio-quantumcore."
[[ -n "$DIRECTORIO_REPOSITORIO" ]] || fallar "Falta --directorio-repositorio."

[[ "$INSTANCIA" =~ ^[a-z0-9][a-z0-9_-]{0,62}$ ]] || \
    fallar "La instancia sólo admite minúsculas, números, guion y guion bajo."
[[ "$DEPARTAMENTO" =~ ^[a-z0-9][a-z0-9_-]{0,62}$ ]] || \
    fallar "Código de departamento inválido."
case "$CARRIL" in
    liviano|pesado|pruebas) ;;
    *) fallar "Carril no autorizado: $CARRIL." ;;
esac
[[ "$MODELO" =~ ^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}$ ]] || \
    fallar "Identificador de modelo inválido."
[[ "$PERFIL_OPENCODE" =~ ^[a-z0-9][a-z0-9_-]{0,62}$ ]] || \
    fallar "Perfil de OpenCode inválido."

[[ $EUID -ne 0 ]] || fallar "Ejecutalo como el usuario ubuntu, no como root."
[[ "$(uname -s)" == "Linux" ]] || fallar "Este instalador sólo admite Linux."
command -v systemctl >/dev/null 2>&1 || fallar "La VM no tiene systemd."
command -v timeout >/dev/null 2>&1 || fallar "Falta la utilidad timeout."

export PATH="$HOME/.local/share/npm/bin:$PATH"
command -v opencode >/dev/null 2>&1 || fallar "OpenCode no está instalado para este usuario."

DIRECTORIO_QUANTUMCORE="$(cd -- "$DIRECTORIO_QUANTUMCORE" 2>/dev/null && pwd -P)" || \
    fallar "No existe el directorio de QuantumCore."
DIRECTORIO_REPOSITORIO="$(cd -- "$DIRECTORIO_REPOSITORIO" 2>/dev/null && pwd -P)" || \
    fallar "No existe el repositorio departamental."

esta_bajo_home "$DIRECTORIO_QUANTUMCORE" || \
    fallar "QuantumCore debe vivir bajo $HOME para respetar el aislamiento del servicio."
esta_bajo_home "$DIRECTORIO_REPOSITORIO" || \
    fallar "El repositorio debe vivir bajo $HOME para respetar el aislamiento del servicio."
[[ -f "$DIRECTORIO_QUANTUMCORE/herramientas/ceo_departamental.py" ]] || \
    fallar "La ruta indicada no es un checkout de QuantumCore."
[[ -d "$DIRECTORIO_REPOSITORIO/.git" ]] || \
    fallar "La ruta departamental no es el checkout principal de un repositorio Git."
[[ -x "$HOME/.local/share/quantumcore/entorno-python/bin/python" ]] || \
    fallar "Falta el entorno Python preparado para Oracle."
[[ -r "$HOME/.config/quantumcore/.env.local" ]] || \
    fallar "Falta ~/.config/quantumcore/.env.local."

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
    fallar "El perfil $PERFIL_OPENCODE no tiene auth.json propio."
install -d -m 700 "$XDG_STATE_HOME" "$XDG_CACHE_HOME" "$OPENCODE_CONFIG_DIR"
timeout 20s opencode auth list >/dev/null 2>&1 || \
    fallar "OpenCode no pudo leer la autenticación del perfil $PERFIL_OPENCODE."

DIRECTORIO_UNIDADES="$HOME/.config/systemd/user"
DIRECTORIO_CONFIGURACIONES="$HOME/.config/quantumcore/trabajadores"
DIRECTORIO_DESPLIEGUE="$HOME/.local/share/quantumcore/despliegue"
ARCHIVO_CONFIGURACION="$DIRECTORIO_CONFIGURACIONES/$INSTANCIA.env"
UNIDAD_INSTANCIA="quantumcore-ceo-departamental@$INSTANCIA.service"

install -d -m 700 "$DIRECTORIO_CONFIGURACIONES" "$DIRECTORIO_DESPLIEGUE"
install -d -m 755 "$DIRECTORIO_UNIDADES"
install -m 755 "$RUTA_ORIGEN/ejecutar_ceo_oracle.sh" \
    "$DIRECTORIO_DESPLIEGUE/ejecutar_ceo_oracle.sh"
install -m 644 "$RUTA_ORIGEN/$NOMBRE_UNIDAD" \
    "$DIRECTORIO_UNIDADES/$NOMBRE_UNIDAD"

ARCHIVO_TEMPORAL="$(mktemp "$DIRECTORIO_CONFIGURACIONES/.${INSTANCIA}.XXXXXX")"
{
    imprimir_variable DEPARTAMENTO "$DEPARTAMENTO"
    imprimir_variable CARRIL "$CARRIL"
    imprimir_variable MODELO "$MODELO"
    imprimir_variable PERFIL_OPENCODE "$PERFIL_OPENCODE"
    imprimir_variable DIRECTORIO_QUANTUMCORE "$DIRECTORIO_QUANTUMCORE"
    imprimir_variable DIRECTORIO_REPOSITORIO "$DIRECTORIO_REPOSITORIO"
} > "$ARCHIVO_TEMPORAL"
chmod 600 "$ARCHIVO_TEMPORAL"

if [[ -e "$ARCHIVO_CONFIGURACION" ]]; then
    if cmp -s -- "$ARCHIVO_TEMPORAL" "$ARCHIVO_CONFIGURACION"; then
        printf 'La configuración %s ya estaba al día.\n' "$INSTANCIA"
        rm -f -- "$ARCHIVO_TEMPORAL"
        ARCHIVO_TEMPORAL=""
    elif [[ $ACTUALIZAR -eq 1 ]]; then
        mv -f -- "$ARCHIVO_TEMPORAL" "$ARCHIVO_CONFIGURACION"
        ARCHIVO_TEMPORAL=""
        printf 'Configuración actualizada: %s\n' "$ARCHIVO_CONFIGURACION"
    else
        fallar "La instancia ya existe con otros valores. Revisala o usá --actualizar."
    fi
else
    mv -- "$ARCHIVO_TEMPORAL" "$ARCHIVO_CONFIGURACION"
    ARCHIVO_TEMPORAL=""
    printf 'Configuración creada: %s\n' "$ARCHIVO_CONFIGURACION"
fi

if ! systemctl --user daemon-reload; then
    [[ $ACTIVAR -eq 0 ]] || fallar "No se pudo recargar el systemd del usuario."
    printf 'AVISO: la unidad quedó instalada, pero systemd --user no estaba disponible.\n' >&2
fi

if [[ $ACTIVAR -eq 1 ]]; then
    command -v loginctl >/dev/null 2>&1 || fallar "Falta loginctl para habilitar persistencia."
    sudo loginctl enable-linger "$USER"
    systemctl --user enable --now "$UNIDAD_INSTANCIA"
    printf 'Worker activo y habilitado al reiniciar: %s\n' "$UNIDAD_INSTANCIA"
else
    printf 'Worker instalado, todavía INACTIVO: %s\n' "$UNIDAD_INSTANCIA"
    printf 'Para activarlo explícitamente:\n'
    printf '  bash %q --instancia %q --departamento %q --carril %q --modelo %q --perfil-opencode %q ' \
        "$RUTA_ORIGEN/instalar_pool_ceos_oracle.sh" "$INSTANCIA" \
        "$DEPARTAMENTO" "$CARRIL" "$MODELO" "$PERFIL_OPENCODE"
    printf -- '--directorio-quantumcore %q --directorio-repositorio %q --actualizar --activar\n' \
        "$DIRECTORIO_QUANTUMCORE" "$DIRECTORIO_REPOSITORIO"
fi
