# ============================================================
#  Electro 27 — Lancement de la démonstration
#  Usage : clic droit > "Executer avec PowerShell"
#      ou : powershell -ExecutionPolicy Bypass -File .\demo.ps1
# ============================================================

$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  ELECTRO 27 - Demonstration AIoT" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Docker
Write-Host "[1/3] Verification de Docker..." -ForegroundColor Yellow
$dockerOk = $false
try { docker info *> $null; $dockerOk = $true } catch { $dockerOk = $false }
if (-not $dockerOk) {
    Write-Host "Docker Desktop n'est pas demarre." -ForegroundColor Red
    Write-Host "Ouverture de Docker Desktop, attendez 'Engine running' puis relancez ce script." -ForegroundColor Red
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe" -ErrorAction SilentlyContinue
    Read-Host "Appuyez sur Entree pour fermer"
    exit 1
}

Write-Host "[1/3] Demarrage des services (Mosquitto, PostgreSQL, Grafana)..." -ForegroundColor Yellow
docker compose up -d
Start-Sleep -Seconds 3
docker compose ps

# 2. Terminaux Python
Write-Host ""
Write-Host "[2/3] Ouverture de la passerelle Fog et des capteurs Edge..." -ForegroundColor Yellow
$cmdFog  = "cd '$PSScriptRoot'; Write-Host 'PASSERELLE FOG' -ForegroundColor Cyan; python fog/fog_gateway.py"
$cmdEdge = "cd '$PSScriptRoot'; Write-Host 'CAPTEURS EDGE' -ForegroundColor Cyan; python edge/simulator.py"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmdFog
Start-Sleep -Seconds 3
Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmdEdge

# 3. Dashboard
Write-Host "[3/3] Ouverture du tableau de bord Grafana..." -ForegroundColor Yellow
Start-Sleep -Seconds 2
Start-Process "http://localhost:3000/d/electro27-energy?kiosk"

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "  Demonstration lancee !" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host "  Dashboard : http://localhost:3000" -ForegroundColor White
Write-Host "  Arreter   : Ctrl+C dans les 2 fenetres Python" -ForegroundColor White
Write-Host "  Services  : docker compose stop" -ForegroundColor White
Write-Host ""
