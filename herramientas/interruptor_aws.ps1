<#
.SINOPSIS
  Prende o apaga, para el repo desde donde lo corras, que la proxima sesion
  de Claude Code pague con la cuenta de AWS en vez de la suscripcion de
  Anthropic.

.DESCRIPCION
  Edita .claude/settings.local.json EN EL DIRECTORIO ACTUAL. No toca la
  sesion que ya esta abierta -eso lo lee una sola vez, al arrancar, asi que
  cambia recien en la proxima que abras para este repo-.

  Es "por repo" a proposito: cada carpeta tiene su propio settings.local.json,
  asi que podes tener QuantumCore pagando con la suscripcion y otro repo
  pagando con AWS al mismo tiempo, cada uno en su propia pestana.

  El archivo queda fuera de Git (.gitignore ya lo excluye).

.PARAMETRO Region
  Region de AWS a usar para Bedrock. Por defecto us-east-1.

.EJEMPLO
  # Desde la carpeta del repo que quiera pagar con AWS:
  powershell -File herramientas\interruptor_aws.ps1

  # Para volver a la suscripcion, corré el mismo comando: alterna solo.
#>

param(
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"

$carpetaClaude = Join-Path (Get-Location) ".claude"
$archivo = Join-Path $carpetaClaude "settings.local.json"

if (-not (Test-Path $carpetaClaude)) {
    New-Item -ItemType Directory -Path $carpetaClaude -Force | Out-Null
}

if (Test-Path $archivo) {
    $config = Get-Content $archivo -Raw -Encoding UTF8 | ConvertFrom-Json
} else {
    $config = New-Object PSObject
}

if (-not (Get-Member -InputObject $config -Name "env" -MemberType NoteProperty)) {
    $config | Add-Member -MemberType NoteProperty -Name "env" -Value (New-Object PSObject)
}

$prendidoAhora = [bool](Get-Member -InputObject $config.env -Name "CLAUDE_CODE_USE_BEDROCK" -MemberType NoteProperty)

if ($prendidoAhora) {
    $config.env.PSObject.Properties.Remove("CLAUDE_CODE_USE_BEDROCK")
    if (Get-Member -InputObject $config.env -Name "AWS_REGION" -MemberType NoteProperty) {
        $config.env.PSObject.Properties.Remove("AWS_REGION")
    }
    $estado = "APAGADO - la proxima sesion de este repo vuelve a pagar con tu suscripcion de Anthropic."
} else {
    $config.env | Add-Member -MemberType NoteProperty -Name "CLAUDE_CODE_USE_BEDROCK" -Value "1" -Force
    $config.env | Add-Member -MemberType NoteProperty -Name "AWS_REGION" -Value $Region -Force
    $estado = "PRENDIDO - la proxima sesion de este repo paga con AWS Bedrock (region $Region)."
}

if (@($config.env.PSObject.Properties).Count -eq 0) {
    $config.PSObject.Properties.Remove("env")
}

($config | ConvertTo-Json -Depth 10) | Set-Content -Path $archivo -Encoding utf8

Write-Host ""
Write-Host "Repositorio: $(Get-Location)"
Write-Host "Archivo:     $archivo"
Write-Host $estado
Write-Host ""
Write-Host "No cambia la sesion que tenes abierta ahora. Cerra esta pestana y abri una" -ForegroundColor Yellow
Write-Host "nueva de este repo para que tome efecto." -ForegroundColor Yellow
