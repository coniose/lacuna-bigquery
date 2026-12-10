# Run on the machine where you are logged in (Skynet). No keys are stored in the repo.
$ErrorActionPreference = "Stop"

# 1. BigQuery login (Application Default Credentials) must exist before anything else.
$adc = Join-Path $env:APPDATA "gcloud\application_default_credentials.json"
if (-not (Test-Path $adc)) {
    Write-Host ""
    Write-Host "Falta o login do BigQuery (Application Default Credentials)." -ForegroundColor Yellow
    if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
        Write-Host "  0) Instale o gcloud:  winget install Google.CloudSDK   (depois abra um PowerShell novo)"
    }
    Write-Host "  1) gcloud auth application-default login      (com a conta dona do projeto lacuna-bigquery)"
    Write-Host "  2) gcloud auth application-default set-quota-project lacuna-bigquery"
    Write-Host "  3) Rode este script de novo."
    exit 1
}

# 2. YouTube OAuth client file must be in this folder.
if (-not (Test-Path "client_secret.json")) {
    Write-Host "Falta o client_secret.json nesta pasta (OAuth client ID do tipo Desktop)." -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "pip install falhou." -ForegroundColor Red; exit 1 }

.\.venv\Scripts\python ingest\youtube_to_bq.py
if ($LASTEXITCODE -ne 0) { Write-Host "youtube_to_bq falhou; parei antes do Analytics." -ForegroundColor Red; exit 1 }

.\.venv\Scripts\python ingest\analytics_to_bq.py
if ($LASTEXITCODE -ne 0) { Write-Host "analytics_to_bq falhou." -ForegroundColor Red; exit 1 }

Write-Host "OK: dados gravados no BigQuery (raw.video_snapshots, raw.video_daily, raw.video_traffic)." -ForegroundColor Green
