#!/usr/bin/env bash
# Prepara Ubuntu en la VM de Oracle para ejecutar CEO departamentales.
#
# No crea la VM (eso lo hace crear_vm_oracle.ps1), no clona repositorios
# privados y no autentica cuentas. Esas tres acciones necesitan una identidad
# y una decisión explícitas de Sergio.

set -Eeuo pipefail
umask 077

DIRECTORIO_QUANTUMCORE=""
SOLO_BASE=0
SOLO_VERIFICAR=0
AGENTES=()

mostrar_ayuda() {
    cat <<'AYUDA'
Uso:
  bash herramientas/preparar_vm_oracle.sh [opciones]

Opciones:
  --directorio-quantumcore RUTA  Checkout de QuantumCore que se va a ejecutar.
                                 Si el guion vive dentro del checkout, se detecta.
  --solo-base                    Instala la base del sistema sin exigir el checkout.
  --agente NOMBRE                Instala una CLI opcional por usuario. Se puede repetir.
                                 Valores: codex, claude-code, opencode.
  --solo-verificar               No cambia nada; comprueba lo que ya está instalado.
  --ayuda                        Muestra esta ayuda.

Ejemplos:
  bash preparar_vm_oracle.sh --solo-base
  bash herramientas/preparar_vm_oracle.sh --agente codex --agente opencode
  bash herramientas/preparar_vm_oracle.sh --solo-verificar --agente codex

El guion nunca pide, copia ni imprime secretos. Las sesiones de las CLIs se
inician después, de forma interactiva y con el mismo usuario que correrá el CEO.
AYUDA
}

fallar() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

agregar_agente() {
    local agente="$1"
    case "$agente" in
        codex|claude-code|opencode) ;;
        *) fallar "Agente desconocido «$agente». Usá codex, claude-code u opencode." ;;
    esac

    local existente
    for existente in "${AGENTES[@]:-}"; do
        [[ "$existente" == "$agente" ]] && return
    done
    AGENTES+=("$agente")
}

while (($#)); do
    case "$1" in
        --directorio-quantumcore)
            (($# >= 2)) || fallar "Falta la ruta después de --directorio-quantumcore."
            DIRECTORIO_QUANTUMCORE="$2"
            shift 2
            ;;
        --solo-base)
            SOLO_BASE=1
            shift
            ;;
        --agente)
            (($# >= 2)) || fallar "Falta el nombre después de --agente."
            agregar_agente "$2"
            shift 2
            ;;
        --solo-verificar)
            SOLO_VERIFICAR=1
            shift
            ;;
        --ayuda|-h)
            mostrar_ayuda
            exit 0
            ;;
        *)
            fallar "Opción desconocida «$1». Usá --ayuda."
            ;;
    esac
done

if [[ -r /etc/os-release ]]; then
    # shellcheck disable=SC1091
    source /etc/os-release
else
    fallar "No se pudo identificar el sistema operativo."
fi
[[ "${ID:-}" == "ubuntu" ]] || fallar "Este guion sólo admite Ubuntu; se detectó «${ID:-desconocido}»."
[[ $EUID -ne 0 ]] || fallar "Ejecutalo como el usuario ubuntu, no como root. El guion usa sudo sólo para apt."

RUTA_GUION="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ -z "$DIRECTORIO_QUANTUMCORE" && -f "$RUTA_GUION/requirements.txt" ]]; then
    DIRECTORIO_QUANTUMCORE="$(cd -- "$RUTA_GUION/.." && pwd)"
fi

if [[ $SOLO_BASE -eq 0 ]]; then
    [[ -n "$DIRECTORIO_QUANTUMCORE" ]] || fallar \
        "No se encontró el checkout. Indicá --directorio-quantumcore o usá --solo-base."
    DIRECTORIO_QUANTUMCORE="$(cd -- "$DIRECTORIO_QUANTUMCORE" 2>/dev/null && pwd)" || \
        fallar "No existe el directorio de QuantumCore."
    [[ -f "$DIRECTORIO_QUANTUMCORE/herramientas/requirements.txt" ]] || fallar \
        "«$DIRECTORIO_QUANTUMCORE» no parece el checkout de QuantumCore."
fi

DIRECTORIO_ESTADO="$HOME/.local/share/quantumcore"
ENTORNO_PYTHON="$DIRECTORIO_ESTADO/entorno-python"
DIRECTORIO_CONFIGURACION="$HOME/.config/quantumcore"
ARCHIVO_ENTORNO="$DIRECTORIO_CONFIGURACION/.env.local"
PREFIJO_NPM="$HOME/.local/share/npm"

comando_de_agente() {
    case "$1" in
        codex) printf 'codex' ;;
        claude-code) printf 'claude' ;;
        opencode) printf 'opencode' ;;
    esac
}

paquete_de_agente() {
    case "$1" in
        codex) printf '@openai/codex' ;;
        claude-code) printf '@anthropic-ai/claude-code' ;;
        opencode) printf 'opencode-ai' ;;
    esac
}

verificar() {
    local faltantes=0
    local comando

    printf 'Verificación de la VM de Oracle\n'
    for comando in git python3 ssh; do
        if command -v "$comando" >/dev/null 2>&1; then
            printf '  BIEN  %s\n' "$comando"
        else
            printf '  FALTA %s\n' "$comando"
            faltantes=1
        fi
    done

    if [[ ${#AGENTES[@]} -gt 0 ]]; then
        for comando in node npm; do
            if command -v "$comando" >/dev/null 2>&1; then
                printf '  BIEN  %s\n' "$comando"
            else
                printf '  FALTA %s\n' "$comando"
                faltantes=1
            fi
        done
    fi

    local agente ejecutable
    for agente in "${AGENTES[@]:-}"; do
        [[ -n "$agente" ]] || continue
        ejecutable="$(comando_de_agente "$agente")"
        if command -v "$ejecutable" >/dev/null 2>&1; then
            printf '  BIEN  agente %s\n' "$ejecutable"
        else
            printf '  FALTA agente %s\n' "$ejecutable"
            faltantes=1
        fi
    done

    if [[ $SOLO_BASE -eq 0 ]]; then
        if [[ -x "$ENTORNO_PYTHON/bin/python" ]] && \
           "$ENTORNO_PYTHON/bin/python" -c 'import psycopg' >/dev/null 2>&1; then
            printf '  BIEN  entorno Python de QuantumCore\n'
        else
            printf '  FALTA entorno Python de QuantumCore\n'
            faltantes=1
        fi

        if [[ -f "$ARCHIVO_ENTORNO" ]]; then
            printf '  BIEN  archivo privado de configuración\n'
        else
            printf '  FALTA archivo privado de configuración\n'
            faltantes=1
        fi
    fi

    [[ $faltantes -eq 0 ]] || return 1
    printf 'VM preparada. La autenticación de cada agente se verifica por separado.\n'
}

if [[ $SOLO_VERIFICAR -eq 1 ]]; then
    export PATH="$PREFIJO_NPM/bin:$PATH"
    verificar
    exit
fi

command -v sudo >/dev/null 2>&1 || fallar "Falta sudo."

printf 'Instalando la base de Ubuntu...\n'
sudo env DEBIAN_FRONTEND=noninteractive apt-get update
sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y \
    ca-certificates curl git jq openssh-client build-essential libpq-dev \
    python3 python3-pip python3-venv

mkdir -p "$DIRECTORIO_ESTADO/repositorios" "$DIRECTORIO_ESTADO/cuentas" \
    "$DIRECTORIO_ESTADO/registros" "$DIRECTORIO_CONFIGURACION"
chmod 700 "$DIRECTORIO_ESTADO" "$DIRECTORIO_ESTADO/repositorios" \
    "$DIRECTORIO_ESTADO/cuentas" "$DIRECTORIO_ESTADO/registros" \
    "$DIRECTORIO_CONFIGURACION"

if [[ ${#AGENTES[@]} -gt 0 ]]; then
    VERSION_NODE=0
    if command -v node >/dev/null 2>&1; then
        VERSION_NODE="$(node -p 'Number(process.versions.node.split(".")[0])')"
    fi

    if ((VERSION_NODE < 18)); then
        printf 'Instalando Node.js desde el repositorio configurado...\n'
        # El paquete de NodeSource ya trae npm. Pedir además el paquete `npm`
        # de Ubuntu 24.04 provoca el conflicto `nodejs : Conflicts: npm`.
        sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y nodejs
        VERSION_NODE="$(node -p 'Number(process.versions.node.split(".")[0])')"
    else
        printf 'Reutilizando Node.js %s ya instalado.\n' "$VERSION_NODE"
    fi

    ((VERSION_NODE >= 18)) || fallar \
        "Ubuntu instaló Node.js $VERSION_NODE; las CLIs requieren Node.js 18 o superior."
    command -v npm >/dev/null 2>&1 || fallar \
        "La instalación de Node.js no dejó npm disponible; revisá el repositorio configurado."

    mkdir -p "$PREFIJO_NPM"
    npm config set prefix "$PREFIJO_NPM"
    export PATH="$PREFIJO_NPM/bin:$PATH"

    MARCA_INICIO='# Inicio: CLIs de QuantumCore'
    MARCA_FIN='# Fin: CLIs de QuantumCore'
    if ! grep -Fq "$MARCA_INICIO" "$HOME/.profile" 2>/dev/null; then
        {
            printf '\n%s\n' "$MARCA_INICIO"
            printf 'export PATH="$HOME/.local/share/npm/bin:$PATH"\n'
            printf '%s\n' "$MARCA_FIN"
        } >> "$HOME/.profile"
    fi

    for agente in "${AGENTES[@]}"; do
        printf 'Instalando %s para el usuario %s...\n' "$agente" "$USER"
        npm install --global "$(paquete_de_agente "$agente")"
    done
fi

if [[ $SOLO_BASE -eq 0 ]]; then
    printf 'Creando el entorno Python de QuantumCore...\n'
    python3 -m venv "$ENTORNO_PYTHON"
    "$ENTORNO_PYTHON/bin/python" -m pip install --upgrade pip
    "$ENTORNO_PYTHON/bin/python" -m pip install \
        --requirement "$DIRECTORIO_QUANTUMCORE/herramientas/requirements.txt"

    if [[ ! -e "$ARCHIVO_ENTORNO" ]]; then
        cat > "$ARCHIVO_ENTORNO" <<'ENTORNO'
# Configuración privada de QuantumCore. Completá los valores sin subir este archivo.
SUPABASE_DB_HOST=
SUPABASE_DB_PORT=5432
SUPABASE_DB_NAME=postgres
SUPABASE_DB_USER=
SUPABASE_DB_PASSWORD=

# Al menos un proveedor si el CEO corre con --agente modelo.
GROQ_API_KEY=
ENTORNO
        chmod 600 "$ARCHIVO_ENTORNO"
        printf 'Se creó la plantilla privada %s\n' "$ARCHIVO_ENTORNO"
    else
        printf 'Se conservó la configuración existente en %s\n' "$ARCHIVO_ENTORNO"
    fi

    if [[ ! -e "$DIRECTORIO_QUANTUMCORE/.env.local" && \
          ! -L "$DIRECTORIO_QUANTUMCORE/.env.local" ]]; then
        ln -s "$ARCHIVO_ENTORNO" "$DIRECTORIO_QUANTUMCORE/.env.local"
        printf 'Se enlazó .env.local con la configuración privada.\n'
    else
        printf 'Se conservó %s/.env.local tal como estaba.\n' "$DIRECTORIO_QUANTUMCORE"
    fi
fi

printf '\nPreparación terminada.\n'
printf '  entorno Python  %s\n' "$ENTORNO_PYTHON"
printf '  repositorios    %s/repositorios\n' "$DIRECTORIO_ESTADO"
printf '  configuración   %s\n' "$ARCHIVO_ENTORNO"
if [[ ${#AGENTES[@]} -gt 0 ]]; then
    printf '\nAbrí una sesión nueva y autenticá manualmente sólo los agentes elegidos:\n'
    for agente in "${AGENTES[@]}"; do
        case "$agente" in
            codex) printf '  codex          # elegí Iniciar sesión con ChatGPT\n' ;;
            claude-code) printf '  claude         # seguí el inicio de sesión interactivo\n' ;;
            opencode) printf '  opencode auth login\n' ;;
        esac
    done
fi
printf '\nControl final:\n'
printf '  bash %q --solo-verificar' "${BASH_SOURCE[0]}"
[[ $SOLO_BASE -eq 1 ]] && printf ' --solo-base'
for agente in "${AGENTES[@]:-}"; do
    [[ -n "$agente" ]] && printf ' --agente %q' "$agente"
done
printf '\n'
