@echo off
REM Lacuna Divergente: autoriza o escopo de RECEITA (yt-analytics-monetary.readonly)
REM e puxa a receita de novembro de 2026 para o receita.csv.
REM Na janela do Google, entre com a conta DONA do canal @lacunapy e marque a permissao de receita.
cd /d E:\lacuna-bigquery\lacuna-bigquery
.venv\Scripts\python -m ingest.receita_mes 2026-11 --gravar
pause
