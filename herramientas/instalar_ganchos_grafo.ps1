$ErrorActionPreference = "Stop"

$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
git -C $raiz config core.hooksPath .githooks

if ($LASTEXITCODE -ne 0) {
    throw "No se pudo configurar la ruta local de ganchos de Git."
}

Write-Host "Ganchos locales instalados: pre-commit y post-checkout."
Write-Host "El grafo se genera con Python y Graphify locales, sin API ni créditos."
