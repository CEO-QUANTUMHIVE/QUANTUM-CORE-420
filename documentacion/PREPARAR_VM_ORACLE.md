# Preparar la VM de Oracle

Hay dos pasos distintos y conviene no mezclarlos:

1. `herramientas/crear_vm_oracle.ps1` crea la infraestructura en Oracle Cloud:
   red, subred, SSH e instancia Ubuntu Ampere.
2. `herramientas/preparar_vm_oracle.sh` prepara Ubuntu para ejecutar los CEO
   departamentales de QuantumCore.

El segundo guion es idempotente. Puede repetirse después de una actualización o
una instalación interrumpida. No clona repositorios privados, no recibe secretos
y no inicia sesiones de Codex, Claude Code u OpenCode.

## Primera preparación

Desde Windows, después de crear la VM, se puede copiar sólo el guion y preparar
la base:

```powershell
scp -i "$env:USERPROFILE\.ssh\quantumcore_oracle" `
  herramientas\preparar_vm_oracle.sh ubuntu@IP_DE_LA_VM:/tmp/
ssh -i "$env:USERPROFILE\.ssh\quantumcore_oracle" ubuntu@IP_DE_LA_VM `
  "bash /tmp/preparar_vm_oracle.sh --solo-base"
```

Luego se copia o clona el checkout autorizado de QuantumCore. Las credenciales
de Git no deben quedar escritas en la URL ni en el guion. Desde el checkout:

```bash
bash herramientas/preparar_vm_oracle.sh \
  --directorio-quantumcore "$PWD" \
  --agente codex \
  --agente opencode
```

Sin `--agente`, el guion instala únicamente el entorno Python. Eso alcanza para
`ceo_departamental.py --agente modelo`, siempre que se configure al menos un
proveedor.

## Qué deja listo

- paquetes de sistema para Git, Python, `psycopg` y SSH;
- entorno Python en `~/.local/share/quantumcore/entorno-python`;
- repositorios, cuentas y registros bajo `~/.local/share/quantumcore/`;
- configuración privada en `~/.config/quantumcore/.env.local`, modo `600`;
- enlace `.env.local` en el checkout, sólo si no existía;
- CLIs opcionales instaladas en el prefijo npm del usuario, nunca con
  `sudo npm`.

La plantilla privada requiere la conexión Postgres de Supabase. Si el CEO usa
`--agente modelo`, también necesita una credencial de un proveedor. No se debe
copiar el `.env.local` de otro departamento ni pegar secretos en la terminal o
en la memoria.

## Autenticación y verificación

La autenticación se hace después y con el mismo usuario `ubuntu` que ejecutará
el CEO:

```bash
codex                 # iniciar sesión con ChatGPT
claude                # inicio interactivo, si fue instalado
opencode auth login   # si fue instalado
```

El guion no automatiza este paso porque una carga de trabajo no puede apropiarse
de una cuenta ni ampliar sus permisos. Para comprobar la máquina sin cambiarla:

```bash
bash herramientas/preparar_vm_oracle.sh \
  --solo-verificar \
  --agente codex \
  --agente opencode
```

La verificación confirma binarios, entorno Python y archivo privado. No prueba
una suscripción, una credencial ni el recorrido real contra QuantumCore.

## Arranque focalizado del CEO

Después de completar `~/.config/quantumcore/.env.local`, activar el entorno y
probar un solo ciclo:

```bash
source ~/.local/share/quantumcore/entorno-python/bin/activate
cd /ruta/a/QuantumCore
python herramientas/ceo_departamental.py CODIGO_DEPARTAMENTO \
  "/ruta/al/repositorio-del-departamento" \
  --agente codex \
  --un-ciclo
```

Un control verde de un ciclo demuestra el entorno local. Sólo una entrega que
quede registrada con su memoria y evidencia demuestra el circuito completo.

