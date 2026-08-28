# Crea la VM de Oracle donde van a vivir los CEO departamentales.
#
# Arma toda la red desde cero —VCN, gateway de internet, ruteo, reglas y
# subred— y después la instancia Ampere A1 con 4 núcleos y 24 GB, que entra
# completa en el Always Free.
#
# Requiere haber corrido antes:
#   oci session authenticate --region us-ashburn-1 --profile-name QUANTUMCORE
#
# Es idempotente: si algo ya existe lo reutiliza, así se puede volver a correr
# después de un "Out of capacity" sin duplicar nada.

$ErrorActionPreference = "Stop"

$OCI     = "C:\Program Files (x86)\Oracle\oci_cli\oci.exe"
$PERFIL  = @("--profile", "QUANTUMCORE", "--auth", "security_token")
$NOMBRE  = "quantumcore"
$CLAVE   = "$env:USERPROFILE\.ssh\quantumcore_oracle"

function Invocar($argumentos) {
    $salida = & $OCI @argumentos @PERFIL --output json | Out-String
    if ($LASTEXITCODE -ne 0) { throw "oci $($argumentos -join ' ') salio $LASTEXITCODE" }
    if ([string]::IsNullOrWhiteSpace($salida)) { return $null }
    return ($salida | ConvertFrom-Json)
}

# ── Clave SSH ─────────────────────────────────────────────────────────────
# La privada se queda acá y nunca sale de esta máquina.
if (-not (Test-Path "$CLAVE.pub")) {
    New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.ssh" | Out-Null
    ssh-keygen -t ed25519 -f $CLAVE -N '""' -C "quantumcore" | Out-Null
    Write-Host "Clave SSH generada en $CLAVE"
} else {
    Write-Host "Clave SSH ya existía en $CLAVE"
}
$publica = Get-Content "$CLAVE.pub" -Raw

# ── Compartimento raíz ────────────────────────────────────────────────────
$ten = (Invocar @("iam","availability-domain","list")).data[0].'compartment-id'

# ── Red ───────────────────────────────────────────────────────────────────
$cidrJson = (ConvertTo-Json @("10.0.0.0/16") -Compress) -replace '"', '\"' 
$vcn = (Invocar @("network","vcn","list","--compartment-id",$ten)).data |
       Where-Object { $_.'display-name' -eq $NOMBRE } | Select-Object -First 1
if (-not $vcn) {
    Write-Host "Creando VCN..."
    $vcn = (Invocar @("network","vcn","create","--compartment-id",$ten,
        "--display-name",$NOMBRE,"--cidr-blocks",$cidrJson,
        "--dns-label","quantumcore","--wait-for-state","AVAILABLE")).data
}
Write-Host "VCN: $($vcn.id)"

$igw = (Invocar @("network","internet-gateway","list","--compartment-id",$ten,"--vcn-id",$vcn.id)).data |
       Select-Object -First 1
if (-not $igw) {
    Write-Host "Creando gateway de internet..."
    $igw = (Invocar @("network","internet-gateway","create","--compartment-id",$ten,
        "--vcn-id",$vcn.id,"--is-enabled","true","--display-name","$NOMBRE-igw",
        "--wait-for-state","AVAILABLE")).data
}

# Ruta por defecto hacia internet, en la tabla que la VCN ya trae.
$ruta = @{ destination = "0.0.0.0/0"; destinationType = "CIDR_BLOCK"; networkEntityId = $igw.id }
$rutaJson = (ConvertTo-Json @($ruta) -Compress) -replace '"', '\"'
Invocar @("network","route-table","update","--rt-id",$vcn.'default-route-table-id',
    "--route-rules",$rutaJson,"--force") | Out-Null
Write-Host "Ruteo a internet listo"

# SSH entrante. Nada más: el resto de las conexiones salen desde la VM.
$reglas = @(
  @{ protocol = "6"; source = "0.0.0.0/0"; isStateless = $false
     tcpOptions = @{ destinationPortRange = @{ min = 22; max = 22 } } }
)
$reglasJson = (ConvertTo-Json @($reglas) -Depth 6 -Compress) -replace '"', '\"'
Invocar @("network","security-list","update","--security-list-id",$vcn.'default-security-list-id',
    "--ingress-security-rules",$reglasJson,"--force") | Out-Null
Write-Host "Regla de SSH lista"

$subred = (Invocar @("network","subnet","list","--compartment-id",$ten,"--vcn-id",$vcn.id)).data |
          Select-Object -First 1
if (-not $subred) {
    Write-Host "Creando subred..."
    $subred = (Invocar @("network","subnet","create","--compartment-id",$ten,"--vcn-id",$vcn.id,
        "--display-name","$NOMBRE-subred","--cidr-block","10.0.1.0/24",
        "--dns-label","principal","--wait-for-state","AVAILABLE")).data
}
Write-Host "Subred: $($subred.id)"

# ── Imagen Ubuntu para ARM ────────────────────────────────────────────────
$imagen = (Invocar @("compute","image","list","--compartment-id",$ten,
    "--operating-system","Canonical Ubuntu","--shape","VM.Standard.A1.Flex",
    "--sort-by","TIMECREATED","--sort-order","DESC")).data | Select-Object -First 1
if (-not $imagen) { throw "No apareció ninguna imagen de Ubuntu para A1.Flex" }
Write-Host "Imagen: $($imagen.'display-name')"

# ── Instancia ─────────────────────────────────────────────────────────────
# Ampere suele estar sin capacidad en Ashburn: se prueban los tres dominios.
$dominios = (Invocar @("iam","availability-domain","list")).data.name
$instancia = $null

$formaJson = (ConvertTo-Json @{ ocpus = 4; memoryInGBs = 24 } -Compress) -replace '"', '\"'
$metadatosJson = (ConvertTo-Json @{ ssh_authorized_keys = $publica.Trim() } -Compress) -replace '"', '\"' 

foreach ($ad in $dominios) {
    Write-Host "Probando $ad ..."
    try {
        $instancia = (Invocar @("compute","instance","launch",
            "--compartment-id",$ten,"--availability-domain",$ad,
            "--display-name","$NOMBRE-departamentos",
            "--shape","VM.Standard.A1.Flex",
            "--shape-config",$formaJson,
            "--image-id",$imagen.id,"--subnet-id",$subred.id,
            "--assign-public-ip","true","--boot-volume-size-in-gbs","100",
            "--metadata",$metadatosJson,
            "--wait-for-state","RUNNING")).data
        break
    } catch {
        if ("$_" -match "Out of host capacity|LimitExceeded") {
            Write-Host "  sin capacidad acá, sigo"
            continue
        }
        throw
    }
}

if (-not $instancia) {
    Write-Host ""
    Write-Host "No hay capacidad Ampere en ningún dominio de Ashburn ahora mismo."
    Write-Host "Es lo habitual: volvé a correr este script más tarde, es idempotente."
    exit 1
}

$vnic = (Invocar @("compute","instance","list-vnics","--instance-id",$instancia.id)).data[0]

Write-Host ""
Write-Host "VM creada."
Write-Host "  nombre  $($instancia.'display-name')"
Write-Host "  IP      $($vnic.'public-ip')"
Write-Host "  entrar  ssh -i `"$CLAVE`" ubuntu@$($vnic.'public-ip')"
Write-Host ""
Write-Host "Siguiente paso: preparar Ubuntu sin copiar secretos."
$guionPreparacion = Join-Path $PSScriptRoot "preparar_vm_oracle.sh"
Write-Host "  copiar  scp -i `"$CLAVE`" `"$guionPreparacion`" ubuntu@$($vnic.'public-ip'):/tmp/"
Write-Host "  base    ssh -i `"$CLAVE`" ubuntu@$($vnic.'public-ip') `"bash /tmp/preparar_vm_oracle.sh --solo-base`""
