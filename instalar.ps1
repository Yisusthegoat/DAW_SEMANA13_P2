$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.\venv\Scripts\python.exe')) {
    python -m venv venv
    if ($LASTEXITCODE -ne 0) { throw 'Se requiere Python 3.12 disponible como python.' }
}
& .\venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
& .\venv\Scripts\python.exe manage.py migrate
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron ejecutar las migraciones.' }
& .\venv\Scripts\python.exe populate_data.py
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron generar los datos.' }
Write-Host 'Listo. Ejecuta .\iniciar.ps1 y abre http://127.0.0.1:8000/'
